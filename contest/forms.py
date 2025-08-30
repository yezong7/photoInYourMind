from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps
from io import BytesIO

from .models import Submission
from .services import generate_captcha, validate_captcha_answer


class SubmissionForm(forms.ModelForm):
    captcha_question = forms.CharField(label='验证码题目', required=False, disabled=True)
    captcha_answer = forms.CharField(label='请输入验证码答案', required=True)
    # 前端选区（相对于原始图的像素坐标）
    crop_x = forms.IntegerField(required=False, min_value=0)
    crop_y = forms.IntegerField(required=False, min_value=0)
    crop_w = forms.IntegerField(required=False, min_value=1)
    crop_h = forms.IntegerField(required=False, min_value=1)

    class Meta:
        model = Submission
        fields = ['title', 'author_name', 'description', 'contact', 'image']

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        q = generate_captcha(request)
        self.fields['captcha_question'].initial = q

    def clean_captcha_answer(self):
        ans = self.cleaned_data.get('captcha_answer')
        if not validate_captcha_answer(self.request, ans):
            raise ValidationError('验证码错误，请重试。')
        return ans

    def clean_image(self):
        img = self.cleaned_data.get('image')
        if not img:
            return img

        # 原始硬限制（防止超大文件压垮内存）
        if img.size > settings.CONTEST_HARD_MAX_IMAGE_MB * 1024 * 1024:
            raise ValidationError(f'图片过大，不能超过 {settings.CONTEST_HARD_MAX_IMAGE_MB}MB')
        if img.size < settings.CONTEST_MIN_IMAGE_MB * 1024 * 1024:
            raise ValidationError(f'图片过小，不能小于 {settings.CONTEST_MIN_IMAGE_MB}MB')

        try:
            im = Image.open(img)
            im = ImageOps.exif_transpose(im)  # 按 EXIF 方向纠正
            im = im.convert('RGB')  # 统一为 RGB，去除 Alpha 便于压缩
            w, h = im.size
            if max(w, h) > settings.CONTEST_HARD_MAX_IMAGE_SIDE:
                raise ValidationError(f'图片分辨率过大，最长边不能超过 {settings.CONTEST_HARD_MAX_IMAGE_SIDE}px')

            # 读取裁剪参数
            x = self.cleaned_data.get('crop_x') or 0
            y = self.cleaned_data.get('crop_y') or 0
            cw = self.cleaned_data.get('crop_w') or w
            ch = self.cleaned_data.get('crop_h') or h
            # 边界修正
            x = max(0, min(x, w - 1))
            y = max(0, min(y, h - 1))
            cw = max(1, min(cw, w - x))
            ch = max(1, min(ch, h - y))
            im = im.crop((x, y, x + cw, y + ch))

            # 最小边检查（裁剪后）
            w2, h2 = im.size
            if min(w2, h2) < settings.CONTEST_MIN_IMAGE_SIDE:
                raise ValidationError(f'裁剪后图片过小，最短边不得小于 {settings.CONTEST_MIN_IMAGE_SIDE}px')

            # 缩放到 2K 以内（最长边不超过 CONTEST_MAX_IMAGE_SIDE）
            max_side = settings.CONTEST_MAX_IMAGE_SIDE
            if max(w2, h2) > max_side:
                if w2 >= h2:
                    new_w = max_side
                    new_h = int(h2 * max_side / w2)
                else:
                    new_h = max_side
                    new_w = int(w2 * max_side / h2)
                im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)

            # 压缩保存为 JPEG（剥离 EXIF）
            out = BytesIO()
            im.save(out, format='JPEG', quality=85, optimize=True)
            data = out.getvalue()
            # 最终业务上限检查
            if len(data) > settings.CONTEST_MAX_IMAGE_MB * 1024 * 1024:
                # 二次压缩降低质量
                out2 = BytesIO()
                im.save(out2, format='JPEG', quality=75, optimize=True)
                data = out2.getvalue()
            img.file = BytesIO(data)
            img.size = len(data)
            img.name = (img.name.rsplit('.', 1)[0] or 'upload') + '.jpg'
        except ValidationError:
            raise
        except Exception:
            raise ValidationError('无法读取或处理图片，请更换后重试。')
        return img
