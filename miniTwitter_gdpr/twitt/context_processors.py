def cookie_consent(request):

    ctx = {
        'show_cookie_banner': not request.COOKIES.get('cookie_consent'),
        'accepted_cookie': request.COOKIES.get('cookie_consent') == 'true',
    }

    # GDPR notifications badge
    if request.user.is_authenticated:
        from twitt.models import GDPRNotification
        ctx['unread_gdpr_notifications'] = (
            GDPRNotification.objects.filter(user=request.user, is_read=False).count()
        )
    else:
        ctx['unread_gdpr_notifications'] = 0

    return ctx