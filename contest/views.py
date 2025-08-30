from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseForbidden, HttpResponse
from django.urls import reverse
from django.db import transaction, models
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.contrib.admin.views.decorators import staff_member_required
from django.conf import settings

from .models import Activity, Submission, Vote, FinalRanking
from .forms import SubmissionForm
from .services import get_voter_id, rate_limit


def activity_list(request):
    activities = Activity.objects.all()
    return render(request, 'activity_list.html', {'activities': activities, 'now': timezone.now()})


def activity_detail(request, pk: int):
    activity = get_object_or_404(Activity, pk=pk)
    submissions = activity.submissions.filter(status='approved').order_by('-likes_count', '-published_at')
    return render(request, 'activity_detail.html', {
        'activity': activity,
        'submissions': submissions,
        'now': timezone.now(),
    })


def submission_detail(request, pk: int):
    sub = get_object_or_404(Submission, pk=pk, status='approved')
    return render(request, 'partials/submission_detail.html', {'s': sub})


def submission_create(request, pk: int):
    activity = get_object_or_404(Activity, pk=pk)
    if not activity.in_submit_window:
        return HttpResponseForbidden('不在报名时间内')
    if request.method == 'POST':
        form = SubmissionForm(request.POST, request.FILES, request=request)
        if form.is_valid():
            sub = form.save(commit=False)
            sub.activity = activity
            sub.status = 'pending'
            sub.save()
            return redirect(reverse('activity_detail', args=[activity.id]))
    else:
        form = SubmissionForm(request=request)
    return render(request, 'submission_form.html', {'form': form, 'activity': activity, 'settings': settings})


@require_POST
def vote_toggle(request, submission_id: int):
    if not settings.ALLOW_ANONYMOUS_VOTE and not request.user.is_authenticated:
        return HttpResponseForbidden('需要登录')
    sub = get_object_or_404(Submission, pk=submission_id, status='approved')
    act = sub.activity
    if act.is_frozen or not act.in_vote_window:
        return HttpResponseForbidden('不在投票时间内或已冻结')

    voter = get_voter_id(request)
    rl_key = f'vote:{voter}'
    if not rate_limit(rl_key, settings.RATE_LIMIT_VOTE_LIMIT, settings.RATE_LIMIT_VOTE_PERIOD):
        return HttpResponseForbidden('请求过于频繁，请稍后再试')

    with transaction.atomic():
        existed = Vote.objects.filter(submission=sub, voter_id=voter)
        if existed.exists():
            # 取消点赞
            existed.delete()
            Submission.objects.filter(pk=sub.pk).update(likes_count=models.F('likes_count') - 1)
        else:
            # 点赞（仅点赞，无点踩）
            Vote.objects.create(submission=sub, voter_id=voter)
            Submission.objects.filter(pk=sub.pk).update(likes_count=models.F('likes_count') + 1)
        sub.refresh_from_db(fields=['likes_count'])

    return JsonResponse({'ok': True, 'likes': sub.likes_count})


@staff_member_required
def freeze_activity_view(request, activity_id: int):
    # 提供一个基于 Web 的冻结入口（也有管理命令）
    activity = get_object_or_404(Activity, pk=activity_id)
    if activity.is_frozen:
        return HttpResponse('已冻结')
    # 只允许在投票结束后冻结
    if timezone.now() < activity.vote_end:
        return HttpResponseBadRequest('投票未结束，无法冻结')
    # 计算排名
    _freeze_activity(activity)
    return HttpResponse('冻结完成')


def _freeze_activity(activity: Activity):
    FinalRanking.objects.filter(activity=activity).delete()
    subs = activity.submissions.filter(status='approved').order_by('-likes_count', 'published_at', 'id')
    rank = 1
    bulk = []
    for s in subs:
        bulk.append(FinalRanking(activity=activity, rank=rank, submission=s, likes_at_freeze=s.likes_count))
        rank += 1
    FinalRanking.objects.bulk_create(bulk)
    activity.is_frozen = True
    activity.save(update_fields=['is_frozen'])
