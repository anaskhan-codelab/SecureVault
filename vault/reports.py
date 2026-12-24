"""A private, in-memory statement. No report files on disk."""

from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from django.http import HttpResponse


def statement_pdf(a, s):
    out = BytesIO()
    c = Canvas(out, pagesize=A4)
    c.setTitle("SecureVault | Statement")

    def header():
        c.setFillColorRGB(0.04, 0.14, 0.26)
        c.rect(0, 735, 596, 110, fill=1, stroke=0)
        c.setFillColorRGB(1, 1, 1)
        c.setFont("Helvetica-Bold", 22)
        c.drawString(40, 792, "SecureVault   /   Loan statement")
        c.setFont("Helvetica", 11)
        c.drawString(
            40,
            761,
            f"CASE {a.pk}     /     {s['status'].upper()}     /     SIMULATION ONLY     /     SVC",
        )
        c.setFillColorRGB(0.05, 0.18, 0.35)
        c.drawString(
            40,
            35,
            f"Private customer copy     /     Times in UTC                                   Page {c.getPageNumber()}",
        )
        return 694

    y = header()
    lines = [
        f"Principal {s['total']}      Paid {s['paid']}      Outstanding {s['balance']}",
        f"Opened {s['opened']:%Y-%m-%d}      Charges 0.00",
        "",
        "No.   Due date          Amount          Left       Status",
    ]
    lines.extend(
        f"{i['number']:>3}   {i['date']}   {i['amount']:>12}   {i['left']:>12}       {i['status']}"
        for i in s["installments"]
    )
    lines += ["", "Date and time        Receipt                  Payment"]
    lines.extend(
        f"{p['date']:%Y-%m-%d %H:%M}     {p['ref']}     {p['amount']:>12}"
        for p in s["payments"]
    )
    if not s["payments"]:
        lines.append("No payments recorded.")
    for line in lines:
        if y < 70:
            c.showPage()
            y = header()
        c.setFont("Courier", 10)
        c.drawString(40, y, line)
        y -= 19
    c.save()
    return HttpResponse(
        out.getvalue(),
        content_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="statement.pdf"'},
    )
