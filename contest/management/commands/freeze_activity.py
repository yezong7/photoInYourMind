from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from contest.models import Activity
from contest.views import _freeze_activity


class Command(BaseCommand):
    help = '冻结指定活动的榜单（投票结束后）'

    def add_arguments(self, parser):
        parser.add_argument('activity_id', type=int)

    def handle(self, *args, **options):
        aid = options['activity_id']
        try:
            activity = Activity.objects.get(pk=aid)
        except Activity.DoesNotExist:
            raise CommandError('活动不存在')
        if timezone.now() < activity.vote_end:
            raise CommandError('投票未结束，无法冻结')
        if activity.is_frozen:
            self.stdout.write(self.style.WARNING('活动已冻结'))
            return
        _freeze_activity(activity)
        self.stdout.write(self.style.SUCCESS('冻结完成'))
