
from instr_ORM import schema_ORM, Instr_ORM
from instrumentorThread import Instrument
caused = []
supressed = []
command_reac3 = [
    '/home/lh/whyenf/bin/whymon.exe',
    '-mode', 'enforce',
    '-sig', '/home/lh/whyenf/examples/enforcement/paper/case_study/arfelt.sig',
    '-formula', '/home/lh/whyenf/examples/enforcement/paper/case_study/formulae_whyenf/arfelt_3_lawfulness.mfotl',
]
class Twit():
	"""
	Twit model which holds twit data
	"""
	content = 'content'
	posted_on = 'posted_on'
	updated_on = 'updated_on'
	author = "author"

	def save(self, *args, **kwargs):

		# At inital set both as current time

		if self.posted_on is None:
			self.posted_on = 'now'
			self.updated_on = 'now'
		else:
			self.updated_on = 'now'

		super(Twit, self).save(*args, **kwargs)
  
instr_dec = Instr_ORM(Twit, {"Twit.content", "Twit.posted_on" , "Twit.save", "Twit.author", }, supressed, caused)

Twit = instr_dec(Twit)