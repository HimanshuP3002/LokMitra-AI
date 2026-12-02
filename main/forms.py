from django import forms
from dj_turnstile.fields import TurnstileField


class FormWithCaptcha(forms.Form):
    captcha = TurnstileField()


