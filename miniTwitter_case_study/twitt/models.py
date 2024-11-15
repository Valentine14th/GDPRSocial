from __future__ import unicode_literals
from django.contrib.auth.models import User

from django.db import models
from ambient_toolbox.models import CommonInfo
from django.utils.timezone import now

from instrlib.instr_ORM import Instr_ORM
from instrlib.global_vars import globals
from twitt.application_globals import app_global

class Follow(CommonInfo):
	"""
	Define Follow model which will hold list of follower and following
	and time when he/she started following
	"""
	follower = models.ForeignKey(User, related_name='follower', db_index=True, on_delete=models.CASCADE)
	following = models.ForeignKey(User, related_name='following', db_index=True, on_delete=models.CASCADE)
	date = models.DateTimeField(default=now)

	class Meta:
		unique_together = ('follower', 'following')


class Twit(CommonInfo):
	"""
	Twit model which holds twit data
	"""
	content = models.CharField(max_length=140)
	posted_on = models.DateTimeField(default=now)
	updated_on = models.DateTimeField(default=now, db_index=True)
	author = models.ForeignKey(User, db_index=True, on_delete=models.CASCADE)

	def save(self, *args, **kwargs):

		# At inital set both as current time

		if self.posted_on is None:
			self.posted_on = now()
			self.updated_on = now()
		else:
			self.updated_on = now()

		super(Twit, self).save(*args, **kwargs)

instr_follow = Instr_ORM(Follow, {"Follow.follower", "Follow.following", "Follow.date", "Follow"})
Follow = instr_follow(Follow)
print("instrumenting follow")
instr_twit = Instr_ORM(Twit, {"Twit.content", "Twit.posted_on", "Twit.updated_on", "Twit.author", "Twit.save", })

Twit = instr_twit(Twit)
print("instrumenting twit")

instr_user = Instr_ORM(User, {"User.first_name", "User.last_name", "User.is_staff", "User.email", "User.save", "User.last_login"})
User = instr_user(User)
print("instrumenting user")

app_global.twit = Twit