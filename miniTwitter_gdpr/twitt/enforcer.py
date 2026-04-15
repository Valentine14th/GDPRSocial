"""
Enforcement instrumentation for the minitwit_gdpr policy.

Maps all 64 events from minitwit_gdpr.sig to application-level actions,
providing schema definitions, suppression/causation handlers, and the
instrumentation mapping that transforms low-level ORM / URL events into
policy events understood by the EnfGuard enforcement engine.
"""

import json
import os
import uuid
import zipfile
from io import BytesIO
from typing import Any, Dict, List

from instrlib.event import Event
from instrlib.pdp import EnfGuard
from instrlib.logger import Logger
from instrlib.pep import InstrumentationMapping, PEP
from instrlib.schema import Schema
from instrlib.middleware import _thread_locals

from Twitter.settings import INSTRLIB_EXE, INSTRLIB_FORMULA, INSTRLIB_LOG, INSTRLIB_SIG, INSTRLIB_FUNC, INSTRLIB_STATE


# =========================================================================
#  HELPERS
# =========================================================================

def _generate_id() -> str:
    return str(uuid.uuid4())[:8]


def _get_request():
    return getattr(_thread_locals, 'request', None)


def _active_purposes(username: str) -> list[str]:
    """Return the list of purposes the user has currently consented to."""
    from twitt.models import ConsentRecord
    purposes = list(
        ConsentRecord.objects.filter(user__username=username)
        .values_list('purpose', flat=True)
    )
    return purposes + ['service']


def _extract_events(args: tuple) -> Dict[str, List]:
    """Normalise proactive (list-of-dicts) and reactive (orig,dict,resp,...) args."""
    if len(args) == 1 and isinstance(args[0], list):
        result: Dict[str, List] = {}
        for ej in args[0]:
            result.setdefault(ej['name'], []).append(tuple(ej['args']))
        return result
    if len(args) >= 2 and isinstance(args[1], dict):
        return args[1]
    return {}


# =========================================================================
#  SUPPRESSION HANDLERS  (6 suppressable events)
# =========================================================================

def suppress_read_handler(orig, event_args, response, *a, **kw):
    return None

def suppress_write_handler(orig, event_args, response, *a, **kw):
    return orig

def suppress_collect_handler(orig, event_args, response, *a, **kw):
    return None

def suppress_consent_handler(orig, event_args, response, *a, **kw):
    return None

def suppress_revoke_handler(orig, event_args, response, *a, **kw):
    return None

def suppress_special_consent_handler(orig, event_args, response, *a, **kw):
    return None

def suppress_lift_restriction_handler(orig, event_args, response, *a, **kw):
    return None


# =========================================================================
#  CAUSATION HANDLERS  (28 causable)
# =========================================================================

_declarations: Dict[str, Dict[str, Any]] = {}

def _ensure_decl(d):
    if d not in _declarations:
        _declarations[d] = {'text': [], 'contains': [], 'contains_data': []}


def noop_handler(*a, **kw):
    pass


def delete_handler(*args, **kwargs):
    from twitt.models import User, Twit
    for da in _extract_events(args).get('Delete', []):
        did = str(da[0])
        if did.startswith('User:all:'):
            try: User.objects.get(username=did.split(':', 2)[2]).delete_data()
            except User.DoesNotExist: pass
        elif '.' in did and ':' in did:
            cls = did.split('.')[0]
            try:
                pk_str = did.rsplit(':', 1)[-1]
                if cls == 'Twit': Twit.objects.filter(pk=pk_str).delete()
                else:
                    pk = int(pk_str)
            except (ValueError, IndexError): pass


def rectify_handler(*args, **kwargs):
    from twitt.models import User, Twit
    for ra in _extract_events(args).get('Rectify', []):
        d_old, d_new = str(ra[0]), str(ra[1])
        if '.' in d_old and ':' in d_old:
            cf, oid = d_old.rsplit(':', 1)
            cn, fn = cf.split('.', 1)
            try:
                Model = {'User': User, 'Twit': Twit}.get(cn)
                if Model:
                    pk = oid if cn == 'Twit' else int(oid)
                    obj = Model.objects.get(pk=pk)
                    setattr(obj, fn, d_new)
                    obj.save(update_fields=[fn])
            except (ValueError, User.DoesNotExist, Twit.DoesNotExist): pass


def declaration_handler(*args, **kwargs):
    for da in _extract_events(args).get('Declaration', []):
        _ensure_decl(str(da[0]))


def has_text_handler(*args, **kwargs):
    for ta in _extract_events(args).get('HasText', []):
        d, t = str(ta[0]), str(ta[1])
        _ensure_decl(d)
        _declarations[d]['text'].append(t)


def contains_handler(*args, **kwargs):
    for ca in _extract_events(args).get('Contains', []):
        d = str(ca[0])
        _ensure_decl(d)
        _declarations[d]['contains'].append(str(ca[1]))


def personal_data_copy_handler(*args, **kwargs):
    """Create JSON export(s) for PersonalDataCopy events and return their file paths."""
    from twitt.models import (
        User, Twit, Follow, Like, Reply, Repost, DirectMessage,
        ConsentRecord, Ad, AdImpression, AdClick, PageVisit,
    )
    export_paths: list[str] = []
    for pa in _extract_events(args).get('PersonalDataCopy', []):
        fid, ds = str(pa[0]), str(pa[1])
        try:
            u = User.objects.get(username=ds)
            data = {
                # ── account ──────────────────────────────────────────
                'username': u.username,
                'first_name': u.first_name,
                'last_name': u.last_name,
                'email': u.email,
                'date_joined': str(u.date_joined),
                'last_login': str(u.last_login),

                # ── tweets ───────────────────────────────────────────
                'twits': [
                    {'id': str(t.pk), 'content': t.content,
                     'posted_on': str(t.posted_on)}
                    for t in Twit.objects.filter(author=u)
                ],

                # ── social graph ─────────────────────────────────────
                'following': list(
                    Follow.objects.filter(follower=u)
                    .values_list('following__username', flat=True)
                ),
                'followers': list(
                    Follow.objects.filter(following=u)
                    .values_list('follower__username', flat=True)
                ),

                # ── likes ────────────────────────────────────────────
                'likes_given': [
                    {'twit_id': str(lk.twit_id), 'created_at': str(lk.created_at)}
                    for lk in Like.objects.filter(user=u)
                ],
                'likes_received': [
                    {'twit_id': str(lk.twit_id),
                     'liked_by': lk.user.username,
                     'created_at': str(lk.created_at)}
                    for lk in Like.objects.filter(twit__author=u)
                ],

                # ── replies ──────────────────────────────────────────
                'replies': [
                    {'id': str(r.pk), 'parent_twit_id': str(r.parent_twit_id),
                     'content': r.content, 'created_at': str(r.created_at)}
                    for r in Reply.objects.filter(author=u)
                ],

                # ── reposts ──────────────────────────────────────────
                'reposts': [
                    {'original_twit_id': str(rp.original_twit_id),
                     'message': rp.message, 'created_at': str(rp.created_at)}
                    for rp in Repost.objects.filter(user=u)
                ],

                # ── direct messages ──────────────────────────────────
                'direct_messages_sent': [
                    {'recipient': dm.recipient.username,
                     'content': dm.content, 'created_at': str(dm.created_at)}
                    for dm in DirectMessage.objects.filter(sender=u)
                ],
                'direct_messages_received': [
                    {'sender': dm.sender.username,
                     'content': dm.content, 'created_at': str(dm.created_at)}
                    for dm in DirectMessage.objects.filter(recipient=u)
                ],

                # ── consent records ──────────────────────────────────
                'consent_records': [
                    {'purpose': cr.purpose, 'is_active': cr.is_active,
                     'created_at': str(cr.created_at),
                     'updated_at': str(cr.updated_at)}
                    for cr in ConsentRecord.objects.filter(user=u)
                ],

                # ── ad interactions ──────────────────────────────────
                'ad_impressions': [
                    {'ad_title': imp.ad.title,
                     'created_at': str(imp.created_at)}
                    for imp in AdImpression.objects.filter(user=u)
                                           .select_related('ad')
                ],
                'ad_clicks': [
                    {'ad_title': clk.ad.title,
                     'created_at': str(clk.created_at)}
                    for clk in AdClick.objects.filter(user=u)
                                      .select_related('ad')
                ],

                # ── page visits ──────────────────────────────────────
                'page_visits': [
                    {'path': pv.path, 'method': pv.method,
                     'visited_at': str(pv.visited_at)}
                    for pv in PageVisit.objects.filter(user=u)
                ],
            }
            d = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'exports')
            os.makedirs(d, exist_ok=True)
            fp = os.path.join(d, f'{fid or ds}.json')
            with open(fp, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            export_paths.append(fp)
            print(f"[GDPR] PersonalDataCopy → {fp}")
        except User.DoesNotExist:
            pass
    return export_paths


def contains_data_handler(*args, **kwargs):
    for ca in _extract_events(args).get('ContainsData', []):
        d = str(ca[0])
        _ensure_decl(d)
        _declarations[d]['contains_data'].append(str(ca[1]))


def _flush_information_handlers(*args, **kwargs) -> list[str]:
    """Process Declaration/HasText/Contains/PersonalDataCopy/ContainsData.
    Returns the list of export file paths produced by PersonalDataCopy."""
    declaration_handler(*args, **kwargs)
    has_text_handler(*args, **kwargs)
    contains_handler(*args, **kwargs)
    export_paths = personal_data_copy_handler(*args, **kwargs)
    contains_data_handler(*args, **kwargs)
    return export_paths if export_paths else []


def inform_handler(*args, **kwargs):
    from twitt.models import GDPRNotification, User
    _flush_information_handlers(*args, **kwargs)
    events = _extract_events(args)
    for ia in events.get('Inform', []):
        ds, decl_id = str(ia[1]), str(ia[2])
        texts = set(_declarations.get(decl_id, {}).get('text', []))
        text = '<br>'.join(sorted(texts)) if texts else f'[Declaration {decl_id}]'
        try:
            GDPRNotification.objects.create(
                user=User.objects.get(username=ds),
                declaration_id=decl_id, text=text)
        except User.DoesNotExist: pass


def activity_record_handler(*args, **kwargs):
    from twitt.models import ActivityLog
    for ar in _extract_events(args).get('ActivityRecord', []):
        ActivityLog.objects.create(
            activity=str(ar[0]), property_name=str(ar[1]), value=str(ar[2]))


def notify_erasure_handler(*args, **kwargs):
    for ne in _extract_events(args).get('NotifyErasure', []):
        print(f"[GDPR] NotifyErasure → entity={ne[0]} data={ne[1]}")


def notify_rectification_handler(*args, **kwargs):
    for nr in _extract_events(args).get('NotifyRectification', []):
        print(f"[GDPR] NotifyRectification → entity={nr[0]} old={nr[1]} new={nr[2]}")


def notify_restriction_handler(*args, **kwargs):
    for nr in _extract_events(args).get('NotifyRestriction', []):
        print(f"[GDPR] NotifyRestriction → entity={nr[0]} data={nr[1]} purpose={nr[2]}")


def send_file_handler(*args, **kwargs):
    for sf in _extract_events(args).get('SendFile', []):
        print(f"[GDPR] SendFile → entity={sf[0]} file={sf[1]}")


def request_response_handler(*args, **kwargs):
    """Handle RequestResponse events.

    A batch may contain Declaration/HasText (notification text),
    PersonalDataCopy (export JSON), and RequestResponse itself.
    We flush them first, then assemble:
      - response_text  = joined declaration texts
      - response_file  = zip archive containing the export JSON(s)

    Note: In the proactive dispatch path, each handler receives only its own
    filtered events.  The Declaration/HasText/PersonalDataCopy handlers will
    have already run (populating _declarations and creating export files on
    disk) but _flush_information_handlers here will only find what is in *our*
    args.  The reactive path (which runs after the proactive path) receives
    ALL events and will overwrite with the full data.
    """
    from django.conf import settings
    from django.core.files.base import ContentFile
    from twitt.models import GDPRRequest

    export_paths = _flush_information_handlers(*args, **kwargs)
    events = _extract_events(args)

    for rr in events.get('RequestResponse', []):
        ds, rq_id, resp_text = str(rr[0]), str(rr[1]), str(rr[2])
        print(f"[GDPR] request_response_handler: ds={ds} rq_id={rq_id}", flush=True)
        try:
            r = GDPRRequest.objects.get(pk=rq_id)
        except GDPRRequest.DoesNotExist:
            print(f"[GDPR] request_response_handler: GDPRRequest {rq_id} NOT FOUND", flush=True)
            continue

        # ── Collect declaration texts (may be populated by prior handler calls) ──
        all_decl_texts: list[str] = []
        for decl_id_set in _declarations.values():
            all_decl_texts.extend(decl_id_set.get('text', []))
        # Use declaration texts if available, else the explicit response text
        text = '\n'.join(dict.fromkeys(all_decl_texts)) if all_decl_texts else resp_text
        r.response_text = text

        # ── Build zip if there are exported data files ──
        # Also look for exports written by a prior personal_data_copy_handler call
        if not export_paths:
            export_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'exports')
            if os.path.isdir(export_dir):
                for fn in os.listdir(export_dir):
                    fp = os.path.join(export_dir, fn)
                    if fn.endswith('.json') and (ds in fn or fn == f'{rq_id}.json'):
                        export_paths.append(fp)

        if export_paths:
            buf = BytesIO()
            with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
                for fp in export_paths:
                    if os.path.isfile(fp):
                        zf.write(fp, os.path.basename(fp))
            buf.seek(0)
            filename = f'gdpr_response_{rq_id}.zip'
            r.response_file.save(filename, ContentFile(buf.read()), save=False)

        r.status = 'completed'
        r.save()
        print(f"[GDPR] RequestResponse → rq={rq_id} ds={ds} "
              f"text_len={len(text)} files={len(export_paths)}", flush=True)


def daily_erasure_review_handler(*args, **kwargs):
    for dr in _extract_events(args).get('DailyErasureReview', []):
        print(f"[GDPR] DailyErasureReview → data={dr[0]}")


def is_portability_request_handler(*args, **kwargs):
    for ip in _extract_events(args).get('IsPortabilityRequest', []):
        print(f"[GDPR] IsPortabilityRequest → rq={ip[0]}")


# =========================================================================
#  SCHEMA  – all events from minitwit_gdpr.sig
# =========================================================================

schema = Schema()

# suppressable (–)
schema.add('Read',                  [str, str, str, str, str])
schema.add('Write',                 [str, str, str, str, str])
schema.add('Collect',               [str, str, str, str])
schema.add('Consent',               [str, str])
schema.add('Revoke',                [str, str])
schema.add('SpecialConsent',        [str, str, str])
schema.add('LiftRestriction',       [str, str, str])

# causable (+)
schema.add('ActivityRecord',        [str, str, str])
schema.add('Contains',              [str, str])
schema.add('ContainsData',          [str, str])
schema.add('DailyErasureReview',    [str])
schema.add('Declaration',           [str])
schema.add('Delete',                [str])
schema.add('HasText',               [str, str])
schema.add('Inform',                [str, str, str])
schema.add('IsLastResortTransfer',  [str, str, str, str, int, int, str])
schema.add('IsPortabilityRequest',  [str])
schema.add('IsStatutoryContractualRequirement', [str, str, str, str])
schema.add('NoteCategory',          [str])
schema.add('NoteCriteria',          [str])
schema.add('NoteDS',                [str])
schema.add('NoteData',              [str])
schema.add('NoteEntity',            [str])
schema.add('NoteInterest',          [str])
schema.add('NoteLegalBasis',        [str])
schema.add('NotePurpose',           [str])
schema.add('NoteRequest',           [str])
schema.add('NoteSpan',              [int])
schema.add('NotifyErasure',         [str, str])
schema.add('NotifyRectification',   [str, str, str])
schema.add('NotifyRestriction',     [str, str, str])
schema.add('PersonalDataCopy',      [str, str])
schema.add('Rectify',               [str, str])
schema.add('RequestResponse',       [str, str, str])
schema.add('SendFile',              [str, str])

# observable (no +/–)
schema.add('AcceptDataUsage',       [str])
schema.add('ContestAccuracy',       [str, str, str])
schema.add('HasCategory',           [str, str])
schema.add('HasIntendedRecipient',  [str, str])
schema.add('IsAdministrativeArrangement', [int, int, int])
schema.add('IsContractualClauses',  [int, str, str, str, str, int])
schema.add('IsErasureRequest',      [str, str])
schema.add('IsFurtherCopy',         [str])
schema.add('IsHealthRelated',       [str])
schema.add('IsNecessaryForImportantPublicInterest', [str, str])
schema.add('IsNecessaryForJudicialClaims',          [str])
schema.add('IsNecessaryForLegalObligation',         [str, str])
schema.add('IsNecessaryForProtectionOfRights',      [str, str])
schema.add('IsNecessaryForPublicInterest',          [str, str])
schema.add('IsNecessaryForSpecialMedicalReasons',   [str])
schema.add('IsNecessaryForSubstantialPublicInterest', [str])
schema.add('IsNecessaryForVitalInterests',          [str, str, str])
schema.add('IsRecipientRequest',    [str, str])
schema.add('IsRestrictionRequest',  [str, str, str])
schema.add('IsSpecialData',         [str, str])
schema.add('PersonalData',          [str, str])
schema.add('RelatesToCriminalConvictionsOrOffences', [str])
schema.add('RequestAccess',         [str, str])
schema.add('RequestObjection',      [str, str, str, str])
schema.add('RequestRectification',  [str, str, str, str])
schema.add('Send',                  [str, str])
schema.add('SpecifiesNewController',[str, str])
schema.add('TP',                    [int])

# =========================================================================
#  PDP
# =========================================================================

pdp = EnfGuard(INSTRLIB_EXE, INSTRLIB_SIG, INSTRLIB_FORMULA, log_file=INSTRLIB_LOG, func=INSTRLIB_FUNC, state_file=INSTRLIB_STATE)


# =========================================================================
#  PEP
# =========================================================================

suppression_handlers: dict[str | tuple[str, ...], Any] = {
    'Read':            suppress_read_handler,
    'Write':           suppress_write_handler,
    'Collect':         suppress_collect_handler,
    'Consent':         suppress_consent_handler,
    'Revoke':          suppress_revoke_handler,
    'SpecialConsent':  suppress_special_consent_handler,
    'LiftRestriction': suppress_lift_restriction_handler,
}

causation_handlers: dict[str | tuple[str, ...], Any] = {
    'Delete':                delete_handler,
    'Rectify':               rectify_handler,
    'Declaration':           declaration_handler,
    'HasText':               has_text_handler,
    'Contains':              contains_handler,
    'ContainsData':          contains_data_handler,
    'Inform':                inform_handler,
    'ActivityRecord':        activity_record_handler,
    'NotifyErasure':         notify_erasure_handler,
    'NotifyRectification':   notify_rectification_handler,
    'NotifyRestriction':     notify_restriction_handler,
    'PersonalDataCopy':      personal_data_copy_handler,
    'SendFile':              send_file_handler,
    'RequestResponse':       request_response_handler,
    'DailyErasureReview':    daily_erasure_review_handler,
    'IsPortabilityRequest':  is_portability_request_handler,
    'IsStatutoryContractualRequirement': noop_handler,
    'IsLastResortTransfer':  noop_handler,
    'IsConsentRequest':      noop_handler,
    'NoteCategory':          noop_handler,
    'NoteCriteria':          noop_handler,
    'NoteDS':                noop_handler,
    'NoteData':              noop_handler,
    'NoteEntity':            noop_handler,
    'NoteInterest':          noop_handler,
    'NoteLegalBasis':        noop_handler,
    'NotePurpose':           noop_handler,
    'NoteRequest':           noop_handler,
    'NoteSpan':              noop_handler,
}


# =========================================================================
#  INSTRUMENTATION MAPPING
# =========================================================================

def read_mapping(action):
    c, f, oid, caller, owner, purpose = (str(a) for a in action.args[:6])
    did = f"{c}.{f}:{oid}"
    return [Event('Read', did, owner, f"view_{c}", purpose, caller),
            Event('PersonalData', did, owner)]


def write_mapping(action):
    c, f, oid, caller, _val, owner, purpose = (str(a) for a in action.args[:7])
    did = f"{c}.{f}:{oid}"
    aid = f"edit_{c}"
    evts = [Event('Write', did, owner, aid, purpose, caller),
            Event('PersonalData', did, owner)]
    for p in _active_purposes(owner):
        evts.append(Event('Collect', aid, did, owner, p))
    return evts


def input_mapping(action):
    v, k, val, caller = (str(a) for a in action.args[:4])

    # ── Cookie Consent ──
    if v == 'SetCookieConsentView':
        if k == 'accept' and val == 'true':
            return Event('Consent', caller, 'personalized_ad')
        if k == 'decline' and val == 'true':
            return Event('Revoke', caller, 'personalized_ad')

    # ── Delete All ──
    if v == 'DeleteAllView' and k == 'delete' and val == 'true':
        return Event('IsErasureRequest', _generate_id(), f'User:all:{caller}')

    # ── Consent Management ──
    if v == 'ConsentManagementView':
        if k == 'give_consent':  return Event('Consent', caller, val)
        if k == 'revoke_consent': return Event('Revoke', caller, val)

    # ── Special Consent ──
    if v == 'SpecialConsentView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r: return Event('SpecialConsent', caller,
                           r.POST.get('purpose', ''), r.POST.get('special_category', ''))

    # ── Request Access ──
    if v == 'RequestAccessView' and k == 'submit' and val == 'true':
        r = _get_request()
        rid = r.POST.get('gdpr_request_id', _generate_id()) if r else _generate_id()
        return Event('RequestAccess', caller, rid)

    # ── Request Rectification ──
    if v == 'RequestRectificationView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r:
            rid = r.POST.get('gdpr_request_id', _generate_id())
            return Event('RequestRectification', caller,
                         r.POST.get('data_id', ''), r.POST.get('new_data', ''), rid)

    # ── Contest Accuracy ──
    if v == 'ContestAccuracyView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r: return Event('ContestAccuracy', caller,
                           r.POST.get('data_id', ''), r.POST.get('new_data', ''))

    # ── Request Objection ──
    if v == 'RequestObjectionView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r:
            did = f"objection_{_generate_id()}"
            rid = r.POST.get('gdpr_request_id', _generate_id())
            return [Event('Declaration', did),
                    Event('HasText', did, r.POST.get('reason', '')),
                    Event('RequestObjection', caller, r.POST.get('purpose', ''), did, rid)]

    # ── Request Erasure ──
    if v == 'RequestErasureView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r:
            rid = r.POST.get('gdpr_request_id', _generate_id())
            return Event('IsErasureRequest', rid, r.POST.get('data_id', ''))

    # ── Request Portability ──
    if v == 'RequestPortabilityView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r:
            rid = r.POST.get('gdpr_request_id', _generate_id())
            nc = r.POST.get('new_controller', '')
            evts = [Event('IsPortabilityRequest', rid)]
            if nc: evts.append(Event('SpecifiesNewController', rid, nc))
            return evts

    # ── Request Restriction ──
    if v == 'RequestRestrictionView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r:
            rid = r.POST.get('gdpr_request_id', _generate_id())
            return Event('IsRestrictionRequest', rid,
                         r.POST.get('data_id', ''), r.POST.get('purpose', ''))

    # ── Request Recipient Info ──
    if v == 'RequestRecipientInfoView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r:
            rid = r.POST.get('gdpr_request_id', _generate_id())
            return Event('IsRecipientRequest', rid, r.POST.get('data_id', ''))

    # ── Further Copy ──
    if v == 'RequestFurtherCopyView' and k == 'submit' and val == 'true':
        r = _get_request()
        rid = r.POST.get('gdpr_request_id', _generate_id()) if r else _generate_id()
        return Event('IsFurtherCopy', rid)

    # ── Signup ──
    if v == 'SignUpView' and k == 'username':
        u = val
        fields = ['User.username', 'User.first_name', 'User.last_name']
        purposes = _active_purposes(u)  # new user → fallback ['service']
        evts = [
            Event('AcceptDataUsage', u),
            Event('Consent', u, 'service'),
        ]
        for f in fields:
            did = f'{f}:{u}'
            evts.append(Event('PersonalData', did, u))
            for p in purposes:
                evts.append(Event('Collect', 'register', did, u, p))
        return evts

    # ── Post Twit ──
    if v == 'PostTwitView' and k == 'content':
        r = _get_request()
        tid = r.POST.get('twit_uid', _generate_id()) if r else _generate_id()
        did = f'Twit.content:{tid}'
        evts = [Event('PersonalData', did, caller)]
        for p in _active_purposes(caller):
            evts.append(Event('Collect', 'post_twit', did, caller, p))
        return evts

    # ── Follow User ──
    if v == 'FollowUserView' and k == 'pk':
        did = f'Follow.following:{caller}_{val}'
        evts = [Event('PersonalData', did, caller)]
        for p in _active_purposes(caller):
            evts.append(Event('Collect', 'follow', did, caller, p))
        return evts

    # ── Admin Claim ──
    if v == 'AdminClaimView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r:
            ct   = r.POST.get('claim_type', '')
            act  = r.POST.get('activity', '')
            did  = r.POST.get('data_id', '')
            ent  = r.POST.get('entity', '')
            purp = r.POST.get('purpose', '')
            det  = r.POST.get('detail', '')
            det2 = r.POST.get('detail2', '')
            m = {
                'judicial':                    lambda: Event('IsNecessaryForJudicialClaims', act),
                'legal_obligation':            lambda: Event('IsNecessaryForLegalObligation', act, det),
                'public_interest':             lambda: Event('IsNecessaryForPublicInterest', act, det),
                'important_public_interest':   lambda: Event('IsNecessaryForImportantPublicInterest', act, det),
                'medical':                     lambda: Event('IsNecessaryForSpecialMedicalReasons', act),
                'substantial_public_interest': lambda: Event('IsNecessaryForSubstantialPublicInterest', act),
                'vital_interests':             lambda: Event('IsNecessaryForVitalInterests', act, ent, det),
                'protection_of_rights':        lambda: Event('IsNecessaryForProtectionOfRights', act, ent),
                'data_category':               lambda: Event('HasCategory', did, det),
                'intended_recipient':          lambda: Event('HasIntendedRecipient', did, ent),
                'health_related':              lambda: Event('IsHealthRelated', det),
                'special_data':                lambda: Event('IsSpecialData', did, det),
                'criminal_data':               lambda: Event('RelatesToCriminalConvictionsOrOffences', did),
                'administrative_arrangement':  lambda: Event('IsAdministrativeArrangement',
                                                             int(det or 0), int(det2 or 0),
                                                             int(r.POST.get('int_field3', 0))),
                'contractual_clauses':         lambda: Event('IsContractualClauses',
                                                             int(det or 0), ent, purp, det2,
                                                             r.POST.get('extra1', ''),
                                                             int(r.POST.get('int_field3', 0))),
            }
            h = m.get(ct)
            if h: return h()

    # ── Admin Lift Restriction ──
    if v == 'AdminLiftRestrictionView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r: return Event('LiftRestriction', 'GDPRSocial, Inc.',
                           r.POST.get('data_id', ''), r.POST.get('request_id', ''))

    # ── Admin Send Data ──
    if v == 'AdminSendDataView' and k == 'submit' and val == 'true':
        r = _get_request()
        if r: return Event('Send', r.POST.get('entity', ''), r.POST.get('data_id', ''))

    return None


def execute_mapping(action):
    method = str(action.args[1])
    owner  = str(action.args[4])
    if method == 'delete_data':
        return Event('Delete', f'User:all:{owner}')
    return None


instrumentation_mapping = InstrumentationMapping({
    'read':    read_mapping,
    'write':   write_mapping,
    'input':   input_mapping,
    'execute': execute_mapping,
})

pep = PEP(
    suppression_handlers    = suppression_handlers,
    causation_handlers      = causation_handlers,
    instrumentation_mapping = instrumentation_mapping,
)

# =========================================================================
#  LOGGER
# =========================================================================

logger = Logger(pep, schema, pdp)
