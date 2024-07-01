from ex_ORM import Twit, instr_dec 
command_reac3 = [
    '/home/lh/whyenf/bin/whymon.exe',
    '-mode', 'enforce',
    '-sig', '/home/lh/whyenf/examples/enforcement/paper/case_study/arfelt.sig',
    '-formula', '/home/lh/whyenf/examples/enforcement/paper/case_study/formulae_whyenf/arfelt_3_lawfulness.mfotl',
]
logger = instr_dec.logger
def main():
    logger.initialize(command_reac3, run_ORM)
    # run_ORM()
def run_ORM():
    a = Twit()
    print(a.author)
    print(a.save)
    print('--------------')
    logger.timerflag.set()  
    
if __name__ == "__main__":
	main()    
  
  
#   class Twit(models.Model):
# 	"""
# 	Twit model which holds twit data
# 	"""
# 	content = models.CharField(max_length=140)
# 	posted_on = models.DateTimeField(default=now)
# 	updated_on = models.DateTimeField(default=now, db_index=True)
# 	author = models.ForeignKey(User, db_index=True)

# 	def save(self, *args, **kwargs):

# 		# At inital set both as current time

# 		if self.posted_on is None:
# 			self.posted_on = now()
# 			self.updated_on = now()
# 		else:
# 			self.updated_on = now()

# 		super(Twit, self).save(*args, **kwargs)
