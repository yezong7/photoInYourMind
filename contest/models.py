from django.db import models
from django.utils import timezone


class Activity(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    submit_start = models.DateTimeField()
    submit_end = models.DateTimeField()
    vote_start = models.DateTimeField()
    vote_end = models.DateTimeField()
    is_frozen = models.BooleanField(default=False)  # 是否已冻结榜单
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def in_submit_window(self):
        now = timezone.now()
        return self.submit_start <= now <= self.submit_end

    @property
    def in_vote_window(self):
        now = timezone.now()
        return self.vote_start <= now <= self.vote_end


class AwardRange(models.Model):
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='award_ranges')
    title = models.CharField(max_length=100)  # 如：前3名、前10名
    start_rank = models.PositiveIntegerField()  # 起始名次(含)
    end_rank = models.PositiveIntegerField()    # 结束名次(含)

    class Meta:
        ordering = ['start_rank']
        unique_together = ('activity', 'start_rank', 'end_rank')

    def __str__(self):
        return f'{self.activity.title} - {self.title} ({self.start_rank}-{self.end_rank})'


class Submission(models.Model):
    STATUS_CHOICES = (
        ('pending', '待审核'),
        ('approved', '已通过'),
        ('rejected', '已驳回'),
        ('down', '已下架'),
    )
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='submissions')
    title = models.CharField(max_length=200)
    author_name = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    contact = models.CharField(max_length=200, help_text='联系方式仅后台可见', blank=True)
    image = models.ImageField(upload_to='submissions/%Y/%m/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    likes_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-published_at', '-created_at']

    def __str__(self):
        return f'{self.title} ({self.activity_id})'


class Vote(models.Model):
    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name='votes')
    voter_id = models.CharField(max_length=128)  # 匿名主体标识（Session/IP+UA哈希）
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('submission', 'voter_id')


class FinalRanking(models.Model):
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='final_rankings')
    rank = models.PositiveIntegerField()
    submission = models.ForeignKey(Submission, on_delete=models.CASCADE)
    likes_at_freeze = models.PositiveIntegerField()

    class Meta:
        unique_together = ('activity', 'rank')
        ordering = ['rank']
