from django.urls import path
from . import accounts as auth, views as v, control as it, guard

handler403 = guard.forbidden
handler404 = guard.error
handler500 = guard.failure
handler400 = lambda request, exception: guard.error(
    request, status=400, title="Invalid request"
)
urlpatterns = [
    path(url, view, name=view.__name__)
    for url, view in [
        ("", v.home),
        ("login/", auth.login),
        ("register/", auth.register),
        ("mfa/", auth.mfa),
        ("reset/", auth.reset),
        ("replace/", auth.replace),
        ("logout/", auth.logout),
        ("dashboard/", v.dashboard),
        ("theme/", v.theme),
        ("profile/", v.profile),
        ("customers/", v.customers),
        ("applications/", v.applications),
        ("apply/", v.apply),
        ("case/<int:pk>/", v.case),
        ("case/<int:pk>/decision/", v.decide),
        ("case/<int:pk>/payment/", v.payment),
        ("case/<int:pk>/statement/", v.statement),
        ("case/<int:pk>/upload/", v.upload),
        ("documents/", v.documents),
        ("files/<uuid:key>/", v.download),
        ("notices/", v.notices),
        ("events/", it.events),
        ("events/export/", it.export),
        ("events/verify/", it.verify),
        ("operations/", it.operations),
        ("operations/change/", it.administer),
    ]
] + [
    path("customers/<int:pk>/", v.profile, name="customer"),
    path("case/<int:pk>/statement.pdf", v.statement, {"pdf": True}, name="pdf"),
]
