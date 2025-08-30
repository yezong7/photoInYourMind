# photoInYourMind (Django)

功能：多活动、仅点赞、匿名(含验证码)+限流、自定义奖项区间、瀑布流+详情抽屉、后台审核、倒计时与榜单冻结。

开发环境
- Python 3.11+
- Django 5+
- 默认 SQLite，缓存为本地内存；生产建议 PostgreSQL + Redis

本地运行步骤（PowerShell）
1) 创建虚拟环境并安装依赖
   - 略（按需自行安装 requirements.txt）
2) 初始化数据库与管理后台
   - python manage.py migrate
   - python manage.py createsuperuser
3) 启动开发服务器
   - python manage.py runserver

后台操作
- 在 /admin 创建活动（设置报名/投票时间）与奖项区间（如“前3名：1-3”）。
- 审核投稿（通过后才展示）。

投票与冻结
- 投票在活动投票窗口内开放；匿名+验证码（简单算术）+基础限流（每分钟默认30次）。
- 截止后可在 /freeze/<activity_id>/ 或使用命令行冻结：
  - python manage.py freeze_activity <activity_id>


可配置项见 photocontest/settings.py 注释。
