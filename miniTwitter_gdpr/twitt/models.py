from __future__ import unicode_literals
import uuid
from typing import Any
from django.contrib.auth.models import AbstractUser # type: ignore

from django.db import models # type: ignore
from ambient_toolbox.models import CommonInfo # type: ignore
from django.utils.timezone import now # type: ignore

from instrlib.django.orm import InstrumentORM

from .enforcer import logger

def info_user(user):
	try:
		return str(user)
	except:
		return ""

@InstrumentORM(logger, 
	           {"User.first_name", "User.last_name", "User.email", "User.save", "User.last_login"},
	           info = info_user, events = {'read', 'write', 'execute'})
class User(AbstractUser):
	
	def delete_data(self):
		self.twit.all().delete()
		self.follower.all().delete()
		self.following.all().delete()
	
def info_follow(follow):
	try:
		return str(object.__getattribute__(follow, 'follower'))
	except:
		return ""

@InstrumentORM(logger, 
			   {"Follow.follower", "Follow.following", "Follow.date", "Follow"}, 
			   info = info_follow, events = {'read', 'write'})
class Follow(CommonInfo):
	"""
	Define Follow model which will hold list of follower and following
	and time when he/she started following
	"""
	follower  : models.ForeignKey    = models.ForeignKey(User, related_name='follower', db_index=True, on_delete=models.CASCADE)
	following : models.ForeignKey    = models.ForeignKey(User, related_name='following', db_index=True, on_delete=models.CASCADE)
	date      : models.DateTimeField = models.DateTimeField(default=now)

	class Meta:
		unique_together = ('follower', 'following')

def info_twit(twit):
	try:
		return str(object.__getattribute__(twit, 'author'))
	except:	
		return ""

@InstrumentORM(logger, 
			   {"Twit.content", "Twit.posted_on", "Twit.updated_on", "Twit.author", "Twit.save"},
			   info = info_twit, events = {'read', 'write'})
class Twit(CommonInfo):
	"""
	Twit model which holds twit data
	"""
	id         : models.UUIDField     = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	content    : models.CharField     = models.CharField(max_length=140)
	posted_on  : models.DateTimeField = models.DateTimeField(default=now)
	updated_on : models.DateTimeField = models.DateTimeField(default=now, db_index=True)
	author     : models.ForeignKey    = models.ForeignKey(User, related_name='twit', db_index=True, on_delete=models.CASCADE)

	def save(self, *args, **kwargs):
		if self.posted_on is None:
			self.posted_on = now()
			self.updated_on = now()
		else:
			self.updated_on = now()
		super(Twit, self).save(*args, **kwargs)


# =========================================================================
# GDPR-related models (NOT instrumented by InstrumentORM to avoid loops)
# =========================================================================

def _gdpr_id():
	return str(uuid.uuid4())[:8]


class GDPRRequest(models.Model):
	"""Tracks all GDPR data-subject requests."""
	REQUEST_TYPES = [
		('access', 'Access Request'),
		('rectification', 'Rectification Request'),
		('erasure', 'Erasure Request'),
		('restriction', 'Restriction Request'),
		('portability', 'Portability Request'),
		('objection', 'Objection'),
		('recipient', 'Recipient Info Request'),
		('further_copy', 'Further Copy Request'),
	]
	STATUS_CHOICES = [
		('pending', 'Pending'),
		('completed', 'Completed'),
	]
	id = models.CharField(primary_key=True, max_length=36, default=_gdpr_id)
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gdpr_requests')
	request_type = models.CharField(max_length=20, choices=REQUEST_TYPES)
	status = models.CharField(max_length=20, default='pending', choices=STATUS_CHOICES)
	data_id = models.CharField(max_length=255, blank=True, default='')
	new_data = models.CharField(max_length=255, blank=True, default='')
	purpose = models.CharField(max_length=100, blank=True, default='')
	declaration_text = models.TextField(blank=True, default='')
	new_controller = models.CharField(max_length=255, blank=True, default='')
	response_text = models.TextField(blank=True, default='')
	response_file = models.FileField(upload_to='gdpr_responses/', blank=True, null=True)
	created_at = models.DateTimeField(default=now)

	def __str__(self):
		return f"{self.request_type}:{self.id}"


class DataRestriction(models.Model):
	"""Tracks active data-processing restrictions."""
	request = models.ForeignKey(GDPRRequest, on_delete=models.CASCADE, related_name='restrictions')
	data_id = models.CharField(max_length=255)
	purpose = models.CharField(max_length=100)
	is_active = models.BooleanField(default=True)
	created_at = models.DateTimeField(default=now)


class AdminClaim(models.Model):
	"""Tracks controller claims for legal bases, special categories, etc."""
	CLAIM_TYPES = [
		('judicial', 'Necessary for Judicial Claims'),
		('legal_obligation', 'Necessary for Legal Obligation'),
		('public_interest', 'Necessary for Public Interest'),
		('important_public_interest', 'Necessary for Important Public Interest'),
		('medical', 'Necessary for Special Medical Reasons'),
		('substantial_public_interest', 'Necessary for Substantial Public Interest'),
		('vital_interests', 'Necessary for Vital Interests'),
		('protection_of_rights', 'Necessary for Protection of Rights'),
		('compatible_purpose', 'Compatible with Purpose'),
		('health_related', 'Health Related'),
		('special_data', 'Special Data Category'),
		('criminal_data', 'Relates to Criminal Convictions'),
		('data_category', 'Has Data Category'),
		('intended_recipient', 'Has Intended Recipient'),
		('administrative_arrangement', 'Administrative Arrangement'),
		('contractual_clauses', 'Contractual Clauses'),
	]
	id = models.CharField(primary_key=True, max_length=36, default=_gdpr_id)
	claim_type = models.CharField(max_length=50, choices=CLAIM_TYPES)
	activity = models.CharField(max_length=255, blank=True, default='')
	data_id = models.CharField(max_length=255, blank=True, default='')
	entity = models.CharField(max_length=255, blank=True, default='')
	purpose = models.CharField(max_length=255, blank=True, default='')
	detail = models.TextField(blank=True, default='')
	detail2 = models.TextField(blank=True, default='')
	created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='admin_claims')
	created_at = models.DateTimeField(default=now)

	def __str__(self):
		return f"{self.get_claim_type_display()} ({self.id})"


class GDPRNotification(models.Model):
	"""Stores enforcement notifications for users (from Inform causation events)."""
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gdpr_notifications')
	declaration_id = models.CharField(max_length=255)
	text = models.TextField()
	is_read = models.BooleanField(default=False)
	created_at = models.DateTimeField(default=now)


class ActivityLog(models.Model):
	"""ROPA (Record of Processing Activities) entries."""
	activity = models.CharField(max_length=255)
	property_name = models.CharField(max_length=255)
	value = models.TextField()
	created_at = models.DateTimeField(default=now)

	def __str__(self):
		return f"{self.activity}.{self.property_name}={self.value}"


class ConsentRecord(models.Model):
	"""Tracks all consents (including special) given by users."""
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consent_records')
	purpose = models.CharField(max_length=100)
	special_category = models.CharField(max_length=100, blank=True, default='')
	is_active = models.BooleanField(default=True)
	created_at = models.DateTimeField(default=now)

	class Meta:
		unique_together = ('user', 'purpose', 'special_category')


# =========================================================================
# Social-interaction models (NOT instrumented by InstrumentORM)
# =========================================================================

class Like(models.Model):
	"""A user 'likes' a twit."""
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='likes')
	twit = models.ForeignKey(Twit, on_delete=models.CASCADE, related_name='likes')
	created_at = models.DateTimeField(default=now)

	class Meta:
		unique_together = ('user', 'twit')

	def __str__(self):
		return f"{self.user} ♥ {self.twit_id}"


class Reply(models.Model):
	"""A reply (answer) to an existing twit."""
	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	parent = models.ForeignKey(Twit, on_delete=models.CASCADE, related_name='replies')
	author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reply_set')
	content = models.CharField(max_length=280)
	created_at = models.DateTimeField(default=now)


class Repost(models.Model):
	"""A repost (retweet) of an existing twit, optionally with a message."""
	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	original = models.ForeignKey(Twit, on_delete=models.CASCADE, related_name='reposts')
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reposts')
	message = models.CharField(max_length=280, blank=True, default='')
	created_at = models.DateTimeField(default=now)


class DirectMessage(models.Model):
	"""A private direct message between two users."""
	sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
	recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
	content = models.TextField(max_length=1000)
	is_read = models.BooleanField(default=False)
	created_at = models.DateTimeField(default=now)

	class Meta:
		ordering = ['-created_at']


# =========================================================================
# Advertising models
# =========================================================================

class Ad(models.Model):
	"""An advertisement created by an admin."""
	title = models.CharField(max_length=200)
	body = models.TextField()
	url = models.URLField(blank=True, default='')
	embedding = models.JSONField(default=list, blank=True,
		help_text='Precomputed embedding vector (list of floats)')
	is_active = models.BooleanField(default=True)
	created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_ads')
	created_at = models.DateTimeField(default=now)

	def __str__(self):
		return self.title


class AdImpression(models.Model):
	"""Records that an ad was shown to a user."""
	ad = models.ForeignKey(Ad, on_delete=models.CASCADE, related_name='impressions')
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ad_impressions')
	created_at = models.DateTimeField(default=now)


class AdClick(models.Model):
	"""Records that a user clicked on an ad."""
	ad = models.ForeignKey(Ad, on_delete=models.CASCADE, related_name='clicks')
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ad_clicks')
	created_at = models.DateTimeField(default=now)


# =========================================================================
# Statistics / analytics models
# =========================================================================

class PageVisit(models.Model):
	"""Tracks page visits for analytics (subject to consent)."""
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='page_visits',
							 null=True, blank=True)
	path = models.CharField(max_length=500)
	method = models.CharField(max_length=10, default='GET')
	status_code = models.PositiveSmallIntegerField(default=200)
	referrer = models.CharField(max_length=1000, blank=True, default='')
	user_agent = models.CharField(max_length=500, blank=True, default='')
	session_key = models.CharField(max_length=40, blank=True, default='')
	ip_hash = models.CharField(max_length=64, blank=True, default='',
		help_text='SHA-256 hash of client IP for anonymous analytics')
	response_time_ms = models.PositiveIntegerField(default=0,
		help_text='Approximate server response time in milliseconds')
	created_at = models.DateTimeField(default=now)

	class Meta:
		indexes = [
			models.Index(fields=['path', 'created_at']),
			models.Index(fields=['user', 'created_at']),
		]
