from django import forms
from django.utils.translation import ugettext_lazy as _


class LinkForm(forms.Form):
    link = forms.URLField(label=_("Link"), max_length=300)
    note = forms.CharField(label=_("Note"), required=False)
