from django import forms

from .validators import validate_article_text


class ArticleForm(forms.Form):
    # No max_length here: it would add a maxlength attribute, and the browser would cut a long paste
    # silently. The length limit is checked (with a message) in validate_article_text.
    text = forms.CharField(
        label="Article",
        widget=forms.Textarea(attrs={
            "rows": 6, "lang": "bn",
            "placeholder": "এখানে একটি পুরো বাংলা সংবাদ paste করুন…",
        }),
        error_messages={"required": "Please paste a news article."},
    )

    def clean_text(self):
        return validate_article_text(self.cleaned_data["text"])
