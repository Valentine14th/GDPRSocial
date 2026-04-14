import uuid

from django.contrib.auth import logout # type: ignore
from django.http import Http404, HttpResponse, HttpResponseBadRequest # type: ignore
from django.contrib.auth.decorators import login_required # type: ignore
from django.shortcuts import get_object_or_404 # type: ignore
from django.template.response import TemplateResponse # type: ignore
from django.utils.decorators import method_decorator # type: ignore
from django.views import View # type: ignore
from django.views.generic import TemplateView, CreateView, FormView, UpdateView # type: ignore

from instrlib.django.purposes import with_purpose
from instrlib.instrument import Instrument

from .models import (Twit, Follow, User, GDPRRequest, DataRestriction,
                     AdminClaim, GDPRNotification, ConsentRecord, ActivityLog)
from twitt.forms import (SignUpForm, TwitForm, SpecialConsentForm,
                         RectificationForm, ContestAccuracyForm, ObjectionForm,
                         ErasureForm, PortabilityForm, RestrictionForm,
                         RecipientInfoForm, AdminClaimForm,
                         AdminLiftRestrictionForm, AdminSendDataForm)
from twitt.enforcer import logger

from instrlib.django.custom_http import redirect, render


def _new_gdpr_request_id() -> str:
    return str(uuid.uuid4())[:8]


class LoginRequiredMixin(object):
	"""It ensures that user is authenticated

	"""

	@method_decorator(login_required)
	def dispatch(self, request, *args, **kwargs):
		return super(LoginRequiredMixin, self).dispatch(request, *args, **kwargs)
	

class HomeView(LoginRequiredMixin, TemplateView):
	"""Home page login is required

	"""
	template_name = 'index.html'

	@with_purpose('personalized_ad')
	def generate_advertisement(self):
		keyword = "GDPR"
		#if self.check_cookie_status():
		if True:
			for user_twit in Twit.filter_check(Twit.objects.filter(author=self.request.user).order_by('-posted_on')[:10]):
				if user_twit.content and keyword.lower() in user_twit.content.lower():
					return ("<p>GDPR compliance is important. "
							"Check out the latest <a target=\"_blank\" "
							"href=\"https://academic.oup.com/book/41324\">"
							"GDPR commentary</a>.</p>")
		return ("<p>Love cooking? "
				"Check out the latest <a target=\"_blank\" "
				"href=\"https://www.bettybossi.ch/de/shop/produkt/the-swiss-cookbook-kochbuch-27048/\">"
				"Swiss cuisine handbook</a>.</p>")

	def get_context_data(self, **kwargs):

		followed_users = list(Follow.objects.filter(follower=self.request.user).values_list('following', flat=True))
		followed_users.append(self.request.user)
		twits = Twit.filter_check(Twit.objects.filter(author__in=followed_users).order_by('-posted_on')[:10])
		
		return {'title'           : 'Your Minitwit home', 
		        'twits'           : twits, 
				'post_form'       : TwitForm,  
				'twit_uid'        : uuid.uuid4(),
				'advertisement'   : self.generate_advertisement(),
				'accepted_cookie' : self.check_cookie_status()}
		
	def check_cookie_status(self):
		return self.request.COOKIES.get('cookie_consent') == 'true'


class FollowUserView(LoginRequiredMixin, CreateView):
	"""Follow a user
	1. In get method returns all user list
	2. In post method follow an user
	"""

	def get(self, request, *args, **kwargs):
		following_list = list(Follow.objects.filter(follower=request.user).values_list('following').values_list('pk', flat=True))
		following_list.append(request.user.pk)
		users = User.objects.exclude(pk__in=following_list)
		return TemplateResponse(request, 'follow.html', {'user_list': users})

	def post(self, request, *args, **kwargs):
		user = get_object_or_404(User, pk=request.POST.get('pk'))

		# Direct follow no notification etc
		# Here AJAX request can be used to optimize the db query

		Follow(follower=request.user, following=user).save()

		# redirect to home page
		return redirect('/')


class AccountProfileView(TemplateView):
	"""Display a user profile

	"""

	template_name = 'account_profile.html'

	def get(self, request, *args, **kwargs):
		context = dict()
		context['user'] = request.user
		return TemplateResponse(request, self.template_name, context)


class FollowListView(LoginRequiredMixin, TemplateView):
	"""List of the users that I am following

	"""
	template_name = "following.html"

	def get_context_data(self, **kwargs):
		followings = Follow.objects.filter(follower=self.request.user).values_list('following', flat=True)
		followings = User.objects.filter(pk__in=followings)
		return {'following_list': followings}


class MyTwitsView(LoginRequiredMixin, TemplateView):
	"""Display all twits made by me

	"""
	template_name = 'my_twits.html'

	def get_context_data(self, **kwargs):
		return {'twit_list': Twit.objects.filter(author=self.request.user)}


class SignUpView(FormView):
	"""Signup a user
	1. In get return a signup form
	2. In post method verify user data and create an user
	"""
	template_name = 'registration/signup.html'

	def get(self, request, *args, **kwargs):
		if request.user.is_authenticated:
			return redirect('/')
		form = SignUpForm()
		return TemplateResponse(request, self.template_name, {'form': form})

	def post(self, request, *args, **kwargs):
		form = SignUpForm(request.POST)
		if form.is_valid():
			form.save()
			return redirect('login')
		return TemplateResponse(request, self.template_name, {'form': form})


class PostTwitView(LoginRequiredMixin, FormView):
	"""Post a twit
	GET method is not allowed so 404
	"""

	def get(self, request, *args, **kwargs):
		raise Http404

	def post(self, request, *args, **kwargs):
		twit_uid = request.POST.get('twit_uid')
		pk = uuid.UUID(twit_uid) if twit_uid else uuid.uuid4()
		instance = Twit(id=pk, author=request.user)
		twit_form = TwitForm(request.POST, instance=instance)
		if twit_form.is_valid():
			twit_form.save()
		else:
			print(twit_form.errors)
		return redirect('/')


class EditTwitView(LoginRequiredMixin, UpdateView):
	"""
	Edit a twit
	"""
	template_name = 'edit_twit.html'

	def get(self, request, *args, **kwargs):
		twit = self.get_twit(request, **kwargs)
		if isinstance(twit, HttpResponse):
			return twit
		form = TwitForm(instance=twit)
		return TemplateResponse(request, self.template_name, {'form': form})

	def post(self, request, *args, **kwargs):
		twit = self.get_twit(request, **kwargs)
		if isinstance(twit, HttpResponse):
			return twit

		form = TwitForm(request.POST, instance=twit)

		if form.is_valid():
			form.save()
			return redirect('/')

		return TemplateResponse(request, self.template_name, {'form': form})

	def get_twit(self, request, **kwargs):
		"""Retrieve a twit from DB and check twit permission
		if requester has permission to edit twit then return
		else return to home page(without any error)
		"""
		pk = kwargs.get('pk')
		twit = get_object_or_404(Twit, pk=pk)

		if twit.author != request.user:
			return redirect('/')
		return twit
	

def custom_logout(request):
	"""
	Logout an user and redirect to home page
	"""
	logout(request)
	return redirect('/')


class SetCookieConsentView(View):
	def post(self, request, *args, **kwargs):
		next_url = request.POST.get('next', '/')
		response = redirect(next_url)
		if 'accept' in request.POST:
			response.set_cookie('cookie_consent', 'true', max_age=60)
		elif 'decline' in request.POST:
			response.set_cookie('cookie_consent', 'false', max_age=60)
		else:
			return HttpResponseBadRequest("Invalid request")
		return response
	

class DeleteAllView(View):
    template_name = 'delete.html'

    def get(self, request, *args, **kwargs):
        next_url = request.GET.get('next', '/')
        return TemplateResponse(request, self.template_name, {'next': next_url})

    def post(self, request, *args, **kwargs):
        next_url = request.POST.get('next', '/')
        if 'delete' in request.POST:
            self.delete_user_data(request.user)
            return redirect(next_url)
        elif 'decline' in request.POST:
            return redirect(next_url)
        return TemplateResponse(request, self.template_name, {'next': next_url})

    def delete_user_data(self, user):
        pass

@login_required
def delete_twit(request, pk):
    return redirect('/')


# =========================================================================
#  Staff-check mixin
# =========================================================================

class StaffRequiredMixin:
    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_staff:
            return TemplateResponse(request, 'error_page.html',
                                    {'error': 'Staff access required.'}, status=403)
        return super().dispatch(request, *args, **kwargs)


# =========================================================================
#  USER-FACING  GDPR VIEWS
# =========================================================================

class GDPRDashboardView(LoginRequiredMixin, TemplateView):
    """Central page for data-subject rights."""
    template_name = 'gdpr/dashboard.html'

    def get_context_data(self, **kwargs):
        user = self.request.user
        return {
            'pending_requests': GDPRRequest.objects.filter(user=user, status='pending').count(),
            'unread_notifications': GDPRNotification.objects.filter(user=user, is_read=False).count(),
            'active_consents': ConsentRecord.objects.filter(user=user, is_active=True),
        }


class ConsentManagementView(LoginRequiredMixin, View):
    """Give or revoke consent for specific purposes."""
    template_name = 'gdpr/consent_management.html'

    def get(self, request, *args, **kwargs):
        records = ConsentRecord.objects.filter(user=request.user)
        return TemplateResponse(request, self.template_name, {
            'consent_records': records,
            'purposes': ['personalized_ad', 'statistics'],
        })

    def post(self, request, *args, **kwargs):
        purpose = ''
        if 'give_consent' in request.POST:
            purpose = request.POST['give_consent']
            ConsentRecord.objects.update_or_create(
                user=request.user, purpose=purpose, special_category='',
                defaults={'is_active': True})
        elif 'revoke_consent' in request.POST:
            purpose = request.POST['revoke_consent']
            ConsentRecord.objects.filter(
                user=request.user, purpose=purpose, special_category='').update(is_active=False)
        return redirect('gdpr_consent')


class SpecialConsentView(LoginRequiredMixin, View):
    """Give consent for special data categories."""
    template_name = 'gdpr/special_consent.html'

    def get(self, request, *args, **kwargs):
        return TemplateResponse(request, self.template_name, {'form': SpecialConsentForm()})

    def post(self, request, *args, **kwargs):
        form = SpecialConsentForm(request.POST)
        if form.is_valid():
            ConsentRecord.objects.update_or_create(
                user=request.user,
                purpose=form.cleaned_data['purpose'],
                special_category=form.cleaned_data['special_category'],
                defaults={'is_active': True})
        return redirect('gdpr_dashboard')


class RequestAccessView(LoginRequiredMixin, View):
    """Request access to all personal data (Art. 15)."""
    template_name = 'gdpr/request_access.html'

    def get(self, request, *args, **kwargs):
        rq_id = _new_gdpr_request_id()
        GDPRRequest.objects.create(id=rq_id, user=request.user, request_type='access')
        return TemplateResponse(request, self.template_name, {
            'gdpr_request_id': rq_id})

    def post(self, request, *args, **kwargs):
        return redirect('gdpr_my_requests')


class RequestRectificationView(LoginRequiredMixin, View):
    """Request rectification of personal data (Art. 16)."""
    template_name = 'gdpr/request_rectification.html'

    def get(self, request, *args, **kwargs):
        rq_id = _new_gdpr_request_id()
        GDPRRequest.objects.create(id=rq_id, user=request.user, request_type='rectification')
        return TemplateResponse(request, self.template_name, {
            'form': RectificationForm(),
            'gdpr_request_id': rq_id})

    def post(self, request, *args, **kwargs):
        form = RectificationForm(request.POST)
        if form.is_valid():
            rq_id = request.POST.get('gdpr_request_id', '')
            GDPRRequest.objects.filter(pk=rq_id).update(
                data_id=form.cleaned_data['data_id'],
                new_data=form.cleaned_data['new_data'])
        return redirect('gdpr_my_requests')


class ContestAccuracyView(LoginRequiredMixin, View):
    """Contest the accuracy of personal data (Art. 16)."""
    template_name = 'gdpr/contest_accuracy.html'

    def get(self, request, *args, **kwargs):
        rq_id = _new_gdpr_request_id()
        GDPRRequest.objects.create(id=rq_id, user=request.user, request_type='rectification')
        return TemplateResponse(request, self.template_name, {
            'form': ContestAccuracyForm(),
            'gdpr_request_id': rq_id})

    def post(self, request, *args, **kwargs):
        form = ContestAccuracyForm(request.POST)
        if form.is_valid():
            rq_id = request.POST.get('gdpr_request_id', '')
            GDPRRequest.objects.filter(pk=rq_id).update(
                data_id=form.cleaned_data['data_id'],
                new_data=form.cleaned_data['new_data'])
        return redirect('gdpr_my_requests')


class RequestObjectionView(LoginRequiredMixin, View):
    """Object to processing for a specific purpose (Art. 21)."""
    template_name = 'gdpr/request_objection.html'

    def get(self, request, *args, **kwargs):
        rq_id = _new_gdpr_request_id()
        GDPRRequest.objects.create(id=rq_id, user=request.user, request_type='objection')
        return TemplateResponse(request, self.template_name, {
            'form': ObjectionForm(),
            'gdpr_request_id': rq_id})

    def post(self, request, *args, **kwargs):
        form = ObjectionForm(request.POST)
        if form.is_valid():
            rq_id = request.POST.get('gdpr_request_id', '')
            GDPRRequest.objects.filter(pk=rq_id).update(
                purpose=form.cleaned_data['purpose'],
                declaration_text=form.cleaned_data['reason'])
        return redirect('gdpr_my_requests')


class RequestErasureView(LoginRequiredMixin, View):
    """Request erasure of personal data (Art. 17)."""
    template_name = 'gdpr/request_erasure.html'

    def get(self, request, *args, **kwargs):
        rq_id = _new_gdpr_request_id()
        GDPRRequest.objects.create(id=rq_id, user=request.user, request_type='erasure')
        return TemplateResponse(request, self.template_name, {
            'form': ErasureForm(),
            'gdpr_request_id': rq_id})

    def post(self, request, *args, **kwargs):
        form = ErasureForm(request.POST)
        if form.is_valid():
            rq_id = request.POST.get('gdpr_request_id', '')
            GDPRRequest.objects.filter(pk=rq_id).update(
                data_id=form.cleaned_data['data_id'])
        return redirect('gdpr_my_requests')


class RequestPortabilityView(LoginRequiredMixin, View):
    """Request data portability (Art. 20)."""
    template_name = 'gdpr/request_portability.html'

    def get(self, request, *args, **kwargs):
        rq_id = _new_gdpr_request_id()
        GDPRRequest.objects.create(id=rq_id, user=request.user, request_type='portability')
        return TemplateResponse(request, self.template_name, {
            'form': PortabilityForm(),
            'gdpr_request_id': rq_id})

    def post(self, request, *args, **kwargs):
        form = PortabilityForm(request.POST)
        if form.is_valid():
            rq_id = request.POST.get('gdpr_request_id', '')
            GDPRRequest.objects.filter(pk=rq_id).update(
                new_controller=form.cleaned_data.get('new_controller', ''))
        return redirect('gdpr_my_requests')


class RequestRestrictionView(LoginRequiredMixin, View):
    """Request restriction of processing (Art. 18)."""
    template_name = 'gdpr/request_restriction.html'

    def get(self, request, *args, **kwargs):
        rq_id = _new_gdpr_request_id()
        GDPRRequest.objects.create(id=rq_id, user=request.user, request_type='restriction')
        return TemplateResponse(request, self.template_name, {
            'form': RestrictionForm(),
            'gdpr_request_id': rq_id})

    def post(self, request, *args, **kwargs):
        form = RestrictionForm(request.POST)
        if form.is_valid():
            rq_id = request.POST.get('gdpr_request_id', '')
            GDPRRequest.objects.filter(pk=rq_id).update(
                data_id=form.cleaned_data['data_id'],
                purpose=form.cleaned_data['purpose'])
            try:
                rq = GDPRRequest.objects.get(pk=rq_id)
                DataRestriction.objects.create(
                    request=rq,
                    data_id=form.cleaned_data['data_id'],
                    purpose=form.cleaned_data['purpose'])
            except GDPRRequest.DoesNotExist:
                pass
        return redirect('gdpr_my_requests')


class RequestRecipientInfoView(LoginRequiredMixin, View):
    """Request info about recipients of personal data (Art. 15(1)(c))."""
    template_name = 'gdpr/request_recipient_info.html'

    def get(self, request, *args, **kwargs):
        rq_id = _new_gdpr_request_id()
        GDPRRequest.objects.create(id=rq_id, user=request.user, request_type='recipient')
        return TemplateResponse(request, self.template_name, {
            'form': RecipientInfoForm(),
            'gdpr_request_id': rq_id})

    def post(self, request, *args, **kwargs):
        form = RecipientInfoForm(request.POST)
        if form.is_valid():
            rq_id = request.POST.get('gdpr_request_id', '')
            GDPRRequest.objects.filter(pk=rq_id).update(
                data_id=form.cleaned_data['data_id'])
        return redirect('gdpr_my_requests')


class RequestFurtherCopyView(LoginRequiredMixin, View):
    """Request an additional copy of personal data (Art. 15(3))."""
    template_name = 'gdpr/request_further_copy.html'

    def get(self, request, *args, **kwargs):
        rq_id = _new_gdpr_request_id()
        GDPRRequest.objects.create(id=rq_id, user=request.user, request_type='further_copy')
        return TemplateResponse(request, self.template_name, {
            'gdpr_request_id': rq_id})

    def post(self, request, *args, **kwargs):
        return redirect('gdpr_my_requests')


class MyRequestsView(LoginRequiredMixin, TemplateView):
    """List the logged-in user's GDPR requests."""
    template_name = 'gdpr/my_requests.html'

    def get_context_data(self, **kwargs):
        return {'requests': GDPRRequest.objects.filter(user=self.request.user).order_by('-created_at')}


class NotificationsView(LoginRequiredMixin, TemplateView):
    """List enforcement notifications for the logged-in user."""
    template_name = 'gdpr/notifications.html'

    def get_context_data(self, **kwargs):
        notes = GDPRNotification.objects.filter(user=self.request.user).order_by('-created_at')
        notes.filter(is_read=False).update(is_read=True)
        return {'notifications': notes}


# =========================================================================
#  ADMIN / CONTROLLER PANEL VIEWS
# =========================================================================

class AdminDashboardView(StaffRequiredMixin, TemplateView):
    """Controller's GDPR admin dashboard."""
    template_name = 'admin_panel/dashboard.html'

    def get_context_data(self, **kwargs):
        return {
            'pending_requests': GDPRRequest.objects.filter(status='pending').order_by('-created_at')[:20],
            'recent_claims': AdminClaim.objects.order_by('-created_at')[:20],
            'active_restrictions': DataRestriction.objects.filter(is_active=True),
            'recent_activity_logs': ActivityLog.objects.order_by('-created_at')[:20],
        }


class AdminClaimView(StaffRequiredMixin, View):
    """Create a controller claim (judicial, legal, etc.)."""
    template_name = 'admin_panel/claim_form.html'

    def get(self, request, *args, **kwargs):
        return TemplateResponse(request, self.template_name, {'form': AdminClaimForm()})

    def post(self, request, *args, **kwargs):
        form = AdminClaimForm(request.POST)
        if form.is_valid():
            AdminClaim.objects.create(
                claim_type=form.cleaned_data['claim_type'],
                activity=form.cleaned_data.get('activity', ''),
                data_id=form.cleaned_data.get('data_id', ''),
                entity=form.cleaned_data.get('entity', ''),
                purpose=form.cleaned_data.get('purpose', ''),
                detail=form.cleaned_data.get('detail', ''),
                detail2=form.cleaned_data.get('detail2', ''),
                created_by=request.user)
        return redirect('admin_dashboard')


class AdminLiftRestrictionView(StaffRequiredMixin, View):
    """Lift a data-processing restriction."""
    template_name = 'admin_panel/lift_restriction.html'

    def get(self, request, *args, **kwargs):
        return TemplateResponse(request, self.template_name, {
            'form': AdminLiftRestrictionForm(),
            'active_restrictions': DataRestriction.objects.filter(is_active=True),
        })

    def post(self, request, *args, **kwargs):
        form = AdminLiftRestrictionForm(request.POST)
        if form.is_valid():
            DataRestriction.objects.filter(
                data_id=form.cleaned_data['data_id'],
                request_id=form.cleaned_data['request_id'],
                is_active=True).update(is_active=False)
        return redirect('admin_dashboard')


class AdminSendDataView(StaffRequiredMixin, View):
    """Send personal data to a third-party entity."""
    template_name = 'admin_panel/send_data.html'

    def get(self, request, *args, **kwargs):
        return TemplateResponse(request, self.template_name, {'form': AdminSendDataForm()})

    def post(self, request, *args, **kwargs):
        form = AdminSendDataForm(request.POST)
        if form.is_valid():
            pass  # Event is emitted through InstrumentURL → input_mapping
        return redirect('admin_dashboard')


class AdminRequestsView(StaffRequiredMixin, TemplateView):
    """View all user GDPR requests."""
    template_name = 'admin_panel/requests.html'

    def get_context_data(self, **kwargs):
        return {'requests': GDPRRequest.objects.all().order_by('-created_at')}
