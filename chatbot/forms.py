from django import forms

from .models import Feedback


class FeedbackForm(forms.Form):
    rating = forms.TypedChoiceField(
        choices=Feedback.RATING_CHOICES,
        coerce=int,
        widget=forms.RadioSelect(attrs={"class": "feedback-rating-options"}),
        error_messages={"invalid_choice": "Choose a rating from 1 to 5."},
    )
    comment = forms.CharField(
        required=False,
        max_length=1000,
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "maxlength": 1000,
                "placeholder": "Tell us what worked well or what we could improve...",
                "class": "feedback-textarea",
            }
        ),
    )
    include_followup = forms.BooleanField(required=False)

    def clean_comment(self):
        return self.cleaned_data["comment"].strip()
