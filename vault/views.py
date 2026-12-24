import uuid
from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import render, redirect
from . import lending as service, crypto
from .accounts import BOTH, form_page
from .audit import record
from .guard import Invalid, Untrusted, route, cases, profiles
from .models import Role, Document, Notice, Event, Application
from .reports import statement_pdf

FIN = ("officer", "customer")


def page(r, query):
    return Paginator(query, 12).get_page(r.GET.get("page"))


def screen(r, title, **kw):
    return render(r, "workspace.html", {"title": title, **kw})


def summarize(a, financial=True):
    a.status = "Under review" if a.state == "review" else a.state.title()
    try:
        decision = service.validate(a)
        if financial:
            a.value = service.money(service.details(a)["amount"])
            if a.state == "approved":
                a.summary = service.statement(a)
                a.status = a.summary["status"]
        elif decision:
            a.by = decision["officer"]
            a.at = a.decision.decided
    except Untrusted:
        a.status = "Untrusted"
        a.value = "—"
    return a


def rows(r, items, action, financial=True):
    results = [summarize(a, financial) for a in items]
    for a in results:
        if a.status == "Untrusted":
            record(r.user, "integrity.alert", [a], "alert")
    record(r.user, action, results)
    return results


@route(public=True)
def home(r):
    return render(r, "home.html")


@route(*Role.values, methods=("POST",))
def theme(r):
    t = r.POST.get("theme")
    if t not in ("dark", "light"):
        raise PermissionDenied
    r.user.theme = t
    r.user.save(update_fields=["theme"])
    record(r.user, "theme.changed")
    return HttpResponse(status=204)


@route(*Role.values)
def dashboard(r):
    u = r.user
    if u.role in FIN:
        query = cases(u).order_by("-submitted")
        labels = ["Pending", "In review", "Approved", "Rejected"]
        counts = [
            query.filter(state=x).count()
            for x in ("pending", "review", "approved", "rejected")
        ]
        record(u, "dashboard.totals", query)
        recent = rows(r, query[:5], "dashboard.recent")
        if u.role == "customer":
            for a in recent:
                if hasattr(a, "summary"):
                    service.reminders(u, a, a.summary)
        return screen(
            r,
            "Overview",
            rows=recent,
            cards=list(zip(labels, counts)),
            chart=[labels, counts],
            overview=True,
        )
    alerts = Event.objects.filter(outcome__in=["denied", "alert"])
    labels = ["Sign-ins", "Failed attempts", "Integrity alerts", "Events"]
    counts = [
        Event.objects.filter(action="login.success").count(),
        Event.objects.filter(action__endswith=".failed").count(),
        alerts.filter(outcome="alert").count(),
        Event.objects.count(),
    ]
    events = list(alerts.order_by("-pk")[:6])
    record(u, "security.overview", events)
    return screen(
        r,
        "Security overview",
        cards=list(zip(labels, counts)),
        chart=[labels[:3], counts[:3]],
        events=events,
        security=True,
        overview=True,
    )


@route(*FIN, "auditor")
def applications(r):
    audit = r.user.role == "auditor"
    query = (
        Application.objects.filter(state__in=["approved", "rejected"])
        if audit
        else cases(r.user)
    )
    selection = r.GET.get("state", "")
    if selection == "loans":
        query = query.filter(state="approved")
    elif selection in ["pending", "review", "approved", "rejected"]:
        query = query.filter(state=selection)
    q = r.GET.get("q", "")[:32]
    if q:
        if q.isascii() and q.isdigit() and len(q) < 16:
            query = query.filter(pk=int(q))
        elif not audit:
            query = query.filter(customer__user__username__icontains=q)
        else:
            query = query.none()
    p = page(r, query.order_by("-submitted"))
    return screen(
        r,
        "Decision register"
        if audit
        else "My loans"
        if selection == "loans"
        else "Applications",
        listing=True,
        rows=rows(r, p, "case.search", not audit),
        page=p,
        audit=audit,
    )


class Apply(forms.Form):
    token = forms.UUIDField(widget=forms.HiddenInput)
    amount = forms.DecimalField(
        max_digits=8,
        decimal_places=2,
        min_value=100,
        max_value=50000,
        label="Amount (SVC)",
        help_text="100 to 50,000 simulation credits. No fees or interest.",
    )
    months = forms.IntegerField(
        min_value=1,
        max_value=12,
        label="Number of installments",
        help_text="1–12 installments, 30 days apart.",
    )
    income = forms.DecimalField(
        max_digits=9, decimal_places=2, min_value=1, label="Monthly income (SVC)"
    )
    employment = forms.CharField(max_length=90)
    purpose = forms.CharField(max_length=180)
    document = forms.FileField(
        label="Fictional supporting document",
        help_text="One PNG up to 1 MiB and two megapixels.",
    )


@route("customer", methods=BOTH)
def apply(r):
    f = Apply(r.POST or None, r.FILES or None, initial={"token": uuid.uuid4()})
    if f.is_valid():
        d = f.cleaned_data.copy()
        d["amount"] = int(d["amount"] * 100)
        d["income"] = int(d["income"] * 100)
        a = service.submit(
            r.user, d, d.pop("token"), service.clean_image(d.pop("document"))
        )
        messages.success(r, "Application submitted.")
        return redirect("case", a.pk)
    return form_page(
        r,
        "New application",
        f,
        "Submit application",
        hint="Use fictional details. Once submitted, only supporting documents can be added before review.",
    )


class Edit(forms.Form):
    phone = forms.RegexField(r"^[0-9 +()-]{5,24}$", required=False)
    address = forms.CharField(max_length=120, required=False)


@route(*FIN, methods=BOTH)
def profile(r, pk=None):
    if pk is None and r.user.role != "customer":
        raise PermissionDenied
    p = profiles(r.user).get(pk=r.user.pk if pk is None else pk)
    if r.method == "POST" and r.user.role != "customer":
        raise PermissionDenied
    data = service.identity(p)
    f = Edit(r.POST or None, initial=data)
    if f.is_valid():
        data.update(f.cleaned_data)
        p.personal = crypto.seal(f"profile:{p.pk}", data)
        p.save()
        record(r.user, "profile.edited", [p])
        messages.success(r, "Contact information updated.")
        return redirect("profile")
    record(r.user, "profile.view", [p])
    return screen(r, "Customer profile", profile=p, personal=data, form=f)


@route("officer")
def customers(r):
    p = page(
        r,
        profiles(r.user)
        .filter(user__username__icontains=r.GET.get("q", "")[:32])
        .order_by("pk"),
    )
    record(r.user, "customers.search", p)
    return screen(r, "Assigned customers", customers=True, page=p)


@route(*FIN)
def case(r, pk):
    a = cases(r.user).get(pk=pk)
    decision = service.validate(a)
    d = service.details(a)
    docs = list(a.document_set.all())
    record(r.user, "case.view", [a, *docs])
    return render(
        r,
        "case.html",
        dict(
            title=f"Application #{pk}",
            a=a,
            details=d,
            documents=docs,
            amount=service.money(d["amount"]),
            income=service.money(d["income"]),
            decision=decision,
            summary=service.statement(a) if a.state == "approved" else None,
            token=uuid.uuid4(),
        ),
    )


@route("officer", methods=("POST",))
def decide(r, pk):
    service.transition(
        r.user, pk, r.POST.get("state"), r.POST.get("reason", "").strip()[:400]
    )
    messages.success(r, "Application updated.")
    return redirect("case", pk)


class Payment(forms.Form):
    amount = forms.DecimalField(max_digits=8, decimal_places=2, min_value=0.01)
    token = forms.UUIDField()


@route("officer", methods=("POST",))
def payment(r, pk):
    f = Payment(r.POST)
    if not f.is_valid():
        raise Invalid("Invalid payment or transaction reference.")
    service.pay(
        r.user, pk, int(f.cleaned_data["amount"] * 100), f.cleaned_data["token"]
    )
    messages.success(r, "Simulated payment recorded. See your receipt below.")
    return redirect("case", pk)


@route(*FIN)
def statement(r, pk, pdf=False):
    a = cases(r.user).get(pk=pk)
    s = service.statement(a)
    record(
        r.user,
        "statement.pdf" if pdf else "statement.view",
        [a, s["loan"], *a.decision.loan.receipt_set.all()],
    )
    if pdf:
        return statement_pdf(a, s)
    return render(
        r, "case.html", dict(a=a, title=f"Statement #{pk}", statement=True, summary=s)
    )


@route("customer", methods=("POST",))
def upload(r, pk):
    a = cases(r.user).get(pk=pk)
    service.validate(a)
    service.attach(r.user, a, service.clean_image(r.FILES.get("document")))
    return redirect("case", pk)


@route(*FIN)
def documents(r):
    p = page(
        r, Document.objects.filter(application__in=cases(r.user)).order_by("-created")
    )
    record(r.user, "documents.list", p)
    return screen(r, "Documents", docs=True, page=p)


@route(*FIN)
def download(r, key):
    d = Document.objects.get(pk=key, application__in=cases(r.user))
    disposition = "attachment" if "save" in r.GET else "inline"
    record(r.user, "document." + disposition, [d, d.application])
    return HttpResponse(
        service.document_data(d),
        content_type="image/png",
        headers={"Content-Disposition": disposition + '; filename="document.png"'},
    )


@route(*FIN)
def notices(r):
    q = cases(r.user)
    if r.user.role == "customer":
        open_cases = list(q.filter(state="approved", decision__loan__closed=None))
        record(r.user, "notices.checked", open_cases)
        for a in open_cases:
            try:
                service.reminders(r.user, a, service.statement(a))
            except Untrusted:
                record(r.user, "integrity.alert", [a], "alert")
    p = page(
        r, Notice.objects.filter(user=r.user, application__in=q).order_by("-created")
    )
    record(r.user, "notices.list", [*p, *[n.application for n in p]])
    return screen(r, "Notifications", notices=True, page=p)
