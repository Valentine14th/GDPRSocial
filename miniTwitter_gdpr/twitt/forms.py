"""""""""""""""""""""""""""""""""""""""""
# @author  sonus
# @date 02 - Apr - 2016
# @copyright sonus
# GitHub http://github.com/sonus21
"""""""""""""""""""""""""""""""""""""""""

from django import forms # type: ignore
from django.contrib.auth.forms import UserCreationForm # type: ignore
from django.contrib.auth import get_user_model # type: ignore
from twitt.models import Twit

User = get_user_model()

class SignUpForm(UserCreationForm):
	class Meta:
		model = User
		fields = ["username", 'first_name', 'last_name']

class TwitForm(forms.ModelForm):
	class Meta:
		model = Twit
		fields = ['content']


# =========================================================================
#  GDPR Forms
# =========================================================================

PURPOSE_CHOICES = [
	('personalized_ad', 'Personalized Advertising'),
	('statistics', 'Statistics / Analytics'),
]

SPECIAL_CATEGORY_CHOICES = [
	('health', 'Health Data'),
	('biometric', 'Biometric Data'),
	('genetic', 'Genetic Data'),
	('political', 'Political Opinions'),
	('religious', 'Religious Beliefs'),
	('ethnic', 'Ethnic Origin'),
	('sexual', 'Sexual Orientation'),
	('trade_union', 'Trade Union Membership'),
]

CLAIM_TYPE_CHOICES = [
	('judicial', 'Necessary for Judicial Claims'),
	('legal_obligation', 'Necessary for Legal Obligation'),
	('public_interest', 'Necessary for Public Interest'),
	('important_public_interest', 'Necessary for Important Public Interest'),
	('medical', 'Necessary for Special Medical Reasons'),
	('substantial_public_interest', 'Necessary for Substantial Public Interest'),
	('vital_interests', 'Necessary for Vital Interests'),
	('protection_of_rights', 'Necessary for Protection of Rights'),
	('compatible_purpose', 'Compatible with Purpose'),
	('data_category', 'Has Data Category'),
	('intended_recipient', 'Has Intended Recipient'),
	('health_related', 'Health Related'),
	('special_data', 'Special Data Category'),
	('criminal_data', 'Relates to Criminal Convictions'),
	('administrative_arrangement', 'Administrative Arrangement'),
	('contractual_clauses', 'Contractual Clauses'),
]


class SpecialConsentForm(forms.Form):
	purpose = forms.ChoiceField(choices=PURPOSE_CHOICES)
	special_category = forms.ChoiceField(choices=SPECIAL_CATEGORY_CHOICES)


class RectificationForm(forms.Form):
	data_id = forms.CharField(max_length=255, label='Data identifier',
							  help_text='e.g. User.first_name:5')
	new_data = forms.CharField(max_length=255, label='Corrected value')


class ContestAccuracyForm(forms.Form):
	data_id = forms.CharField(max_length=255, label='Data identifier')
	new_data = forms.CharField(max_length=255, label='Value you believe is correct')


class ObjectionForm(forms.Form):
	purpose = forms.ChoiceField(choices=PURPOSE_CHOICES)
	reason = forms.CharField(widget=forms.Textarea, label='Reason for objection')


class ErasureForm(forms.Form):
	data_id = forms.CharField(max_length=255, label='Data identifier to erase',
							  help_text='e.g. User:all:username or Twit.content:42')


class PortabilityForm(forms.Form):
	new_controller = forms.CharField(max_length=255, required=False,
									 label='New controller (optional)',
									 help_text='Leave blank for a copy only')


class RestrictionForm(forms.Form):
	data_id = forms.CharField(max_length=255, label='Data identifier')
	purpose = forms.ChoiceField(choices=PURPOSE_CHOICES, label='Purpose to restrict')


class RecipientInfoForm(forms.Form):
	data_id = forms.CharField(max_length=255, label='Data identifier')


class AdminClaimForm(forms.Form):
	claim_type = forms.ChoiceField(choices=CLAIM_TYPE_CHOICES)
	activity = forms.CharField(max_length=255, required=False, label='Activity')
	data_id = forms.CharField(max_length=255, required=False, label='Data identifier')
	entity = forms.CharField(max_length=255, required=False, label='Entity')
	purpose = forms.CharField(max_length=255, required=False, label='Purpose')
	detail = forms.CharField(widget=forms.Textarea, required=False, label='Detail / Legal basis')
	detail2 = forms.CharField(widget=forms.Textarea, required=False, label='Detail 2')


class AdminLiftRestrictionForm(forms.Form):
	data_id = forms.CharField(max_length=255, label='Data identifier')
	request_id = forms.CharField(max_length=36, label='Original restriction request ID')


class AdminSendDataForm(forms.Form):
	entity = forms.CharField(max_length=255, label='Recipient entity')
	data_id = forms.CharField(max_length=255, label='Data identifier to send')
