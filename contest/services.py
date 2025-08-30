import hashlib
import random
import time
from django.core.cache import cache
from django.conf import settings
from django.http import HttpRequest

CAPTCHA_SESSION_KEY = 'contest_captcha_answer'


def get_client_ip(request: HttpRequest) -> str:
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '0.0.0.0')


def get_voter_id(request: HttpRequest) -> str:
    # 优先 Session；回退 IP+UA
    if not request.session.session_key:
        request.session.create()
    sk = request.session.session_key or ''
    ip = get_client_ip(request)
    ua = request.META.get('HTTP_USER_AGENT', '')
    h = hashlib.sha256(f'{sk}|{ip}|{ua}'.encode('utf-8')).hexdigest()
    return h


def rate_limit(key: str, limit: int, period: int) -> bool:
    # 返回是否允许（True=通过，False=超限）
    now_bucket = int(time.time() // period)
    cache_key = f'rl:{key}:{now_bucket}'
    val = cache.get(cache_key, 0)
    if val >= limit:
        return False
    try:
        cache.incr(cache_key)
    except Exception:
        # locmem 不支持 incr 未初始化键
        cache.set(cache_key, val + 1, timeout=period)
    cache.touch(cache_key, period)
    return True


def generate_captcha(request: HttpRequest) -> str:
    a = random.randint(1, 9)
    b = random.randint(1, 9)
    ops = [('+', a + b), ('-', a - b), ('x', a * b)]
    op, res = random.choice(ops)
    question = f'验证码: {a} {op} {b} = ?'
    request.session[CAPTCHA_SESSION_KEY] = str(res)
    return question


def validate_captcha_answer(request: HttpRequest, answer: str) -> bool:
    expect = request.session.get(CAPTCHA_SESSION_KEY)
    return expect is not None and str(answer).strip() == str(expect).strip()
