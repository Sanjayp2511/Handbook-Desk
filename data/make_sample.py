"""Generate the included fictional handbook. Requires ReportLab."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.lib.pagesizes import A4

pages = [
    ('School day', [
        ('Arrival and assembly', 'The school gate opens at 8:15 a.m. Morning assembly starts at 8:45 a.m. Students arriving after assembly starts should sign in at the front office.'),
        ('Early pickup', 'For early pickup, a parent or authorised guardian signs the student out at the front office and shows a photo ID.'),
        ('Forgotten items', 'Lost property can be collected from the front office on Friday between 3:30 and 4:00 p.m.')]),
    ('Uniform and sports kit', [
        ('Regular uniform', 'The regular uniform is a white shirt, navy trousers or a navy skirt, and black shoes. Wear it on days without a scheduled PE class.'),
        ('PE uniform', 'On PE days, students wear the school sports T-shirt, navy track pants and non-marking shoes. Bring a labelled water bottle.'),
        ('Uniform exception', 'If a student cannot wear the required uniform for a day, a parent should send a note to the class teacher.')]),
    ('Fees and receipts', [
        ('Term fee deadline', 'Term fees are due by the 10th of the first month of each term. Check the family portal for the amount and invoice.'),
        ('Fee payment methods', 'Pay by UPI through the family portal or by card at the school office. Keep the payment reference until the receipt appears.'),
        ('Downloading receipts', 'To download a fee receipt, open the family portal, choose Payments, and select the paid invoice.')]),
    ('Attendance and leave', [
        ('Sick leave', 'For sick leave, notify the class teacher through the family portal by 9:00 a.m. on the first day of absence.'),
        ('Planned leave', 'For planned leave, submit the leave form to the class teacher at least three school days in advance.'),
        ('Medical certificate', 'A medical certificate is required on return after three consecutive school days of illness.')]),
    ('Family and teacher communication', [
        ('Parent-teacher appointments', 'Families can request a parent-teacher appointment through the family portal. Teachers confirm a slot within two working days.'),
        ('Circulars and updates', 'Class circulars are published in the Announcements section of the family portal. Teachers can post class reminders there.'),
        ('Updating contact details', 'To update a phone number or emergency contact, submit a signed contact update form to the front office.')]),
]

c = canvas.Canvas(str(Path(__file__).with_name('Sample School Handbook.pdf')), pagesize=A4, invariant=1)
c.setTitle('Sample School Handbook (fictional portfolio demo)')
c.setAuthor('Handbook Desk')
for page, (title, sections) in enumerate(pages, 1):
    c.setFillColor(HexColor('#172b3f')); c.rect(0, 666, 595, 176, fill=1, stroke=0)
    c.setFillColor(HexColor('#a8e4d5')); c.setFont('Helvetica-Bold', 10); c.drawString(48, 792, 'HANDBOOK DESK / SAMPLE SCHOOL HANDBOOK')
    c.setFillColor(HexColor('#ffffff')); c.setFont('Helvetica-Bold', 27); c.drawString(48, 722, title)
    c.setStrokeColor(HexColor('#64b7a4')); c.setLineWidth(2); c.line(48, 696, 89, 696)
    y = 608
    for heading, prose in sections:
        c.setFillColor(HexColor('#172b3f')); c.setFont('Helvetica-Bold', 15); c.drawString(48, y, heading); y -= 26
        c.setFillColor(HexColor('#354759')); c.setFont('Helvetica', 12)
        for line in simpleSplit(prose, 'Helvetica', 12, 495):
            c.drawString(48, y, line); y -= 18
        y -= 38
    c.setStrokeColor(HexColor('#d8e3e8')); c.setLineWidth(0.7); c.line(48, 75, 547, 75)
    c.setFillColor(HexColor('#435768')); c.setFont('Helvetica', 10)
    c.drawString(48, 51, 'Fictional example. Not an actual school policy.'); c.drawRightString(547, 51, str(page))
    c.showPage()
c.save()
