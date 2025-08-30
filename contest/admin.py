from django.contrib import admin
from .models import Activity, Submission, Vote, AwardRange, FinalRanking


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ('title', 'submit_start', 'submit_end', 'vote_start', 'vote_end', 'is_frozen')
    list_filter = ('is_frozen',)
    search_fields = ('title',)


@admin.register(AwardRange)
class AwardRangeAdmin(admin.ModelAdmin):
    list_display = ('activity', 'title', 'start_rank', 'end_rank')
    list_filter = ('activity',)


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('title', 'activity', 'author_name', 'status', 'likes_count', 'created_at', 'published_at')
    list_filter = ('activity', 'status')
    search_fields = ('title', 'author_name')
    actions = ['approve', 'reject', 'take_down']

    @admin.action(description='审核通过')
    def approve(self, request, queryset):
        cnt = queryset.update(status='approved')
        for s in queryset:
            if not s.published_at:
                s.published_at = s.created_at
                s.save(update_fields=['published_at'])
        self.message_user(request, f'已通过 {cnt} 条')

    @admin.action(description='驳回')
    def reject(self, request, queryset):
        cnt = queryset.update(status='rejected')
        self.message_user(request, f'已驳回 {cnt} 条')

    @admin.action(description='下架')
    def take_down(self, request, queryset):
        cnt = queryset.update(status='down')
        self.message_user(request, f'已下架 {cnt} 条')


@admin.register(FinalRanking)
class FinalRankingAdmin(admin.ModelAdmin):
    list_display = ('activity', 'rank', 'submission', 'likes_at_freeze')


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('submission', 'voter_id', 'created_at')
    search_fields = ('voter_id',)
