from functools import wraps
import logging
import time
import secmatrix.tools as _tools
from django.http import HttpRequest, HttpResponse
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.admin.views.decorators import user_passes_test

logger = logging.getLogger(__name__)

DECORATOR_SESSION_TIMEOUT_KEY = "_decorator_session_init_timestamp_"


def admin_required(
    function=None, redirect_field_name=REDIRECT_FIELD_NAME, login_url=None
):
    """
    Decorator for views that checks that the user is logged in, redirecting
    to the log-in page if necessary.
    """
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated and u.is_active and u.is_admin,
        login_url=login_url,
        redirect_field_name=redirect_field_name,
    )
    if function:
        return actual_decorator(function)
    return actual_decorator


def track_request(view_func):
    @wraps(view_func)
    def _wrapped(request: HttpRequest, *args, **kwargs) -> HttpResponse:
        # track: tenta ?t=..., senão cai para a query string crua
        track = request.GET.get('t', None)
        if track is None:
            track = request.META.get('QUERY_STRING', None)

        if kwargs is not None and isinstance(kwargs, dict) and kwargs.get('tag', None) is not None and \
                kwargs.get('tag', '').strip() != '':
            track = kwargs.get('tag', '')

        print("Decorator", track)
        print("Decorator", kwargs)
        if track is not None:

            # IP do cliente (como você pediu, diretamente do REMOTE_ADDR)
            remote_addr = _tools.get_ip(request)
            user_agent = _tools.get_user_agent(request)

            # Disponibiliza para a view/middlewares seguintes
            request._client_ip = remote_addr
            request._track = track
            request._user_agent = user_agent

            # (opcional) log para auditoria
            logger.debug(
                "view=%s remote_addr=%s track=%s path=%s",
                view_func.__name__, remote_addr, track, request.get_full_path()
            )

            eml = EmailTracking.add_track(
                track_code=track,
                view=view_func.__name__,
                ip_addr=remote_addr,
                user_agent=user_agent
            )
            if eml is not None:
                request._track = eml.tracking

        return view_func(request, *args, **kwargs)
    return _wrapped


def short_session_timeout(view_func, expire_seconds: int = 300):
    @wraps(view_func)
    def _wrapped(request: HttpRequest, *args, **kwargs) -> HttpResponse:

        if not hasattr(request, "session") or request.session.is_empty():
            return view_func(request, *args, **kwargs)

        if request.session.get(DECORATOR_SESSION_TIMEOUT_KEY, None) is None:
            request.session[DECORATOR_SESSION_TIMEOUT_KEY] = time.time()

        init_time = request.session[DECORATOR_SESSION_TIMEOUT_KEY]
        session_is_expired = time.time() - init_time > expire_seconds
        if session_is_expired:
            request.session.flush()
        else:
            request.session[DECORATOR_SESSION_TIMEOUT_KEY] = time.time()

        return view_func(request, *args, **kwargs)
    return _wrapped
