from django.db import migrations


def normalize_complaint_statuses(apps, schema_editor):
    Complaint = apps.get_model('marketplace', 'Complaint')
    ComplaintStatusLog = apps.get_model('marketplace', 'ComplaintStatusLog')
    for complaint in Complaint.objects.filter(status='IN_REVIEW').iterator():
        complaint.status = 'UNDER_REVIEW'
        complaint.save(update_fields=['status'])
        actor = complaint.customer
        if actor:
            ComplaintStatusLog.objects.get_or_create(
                complaint_id=complaint.pk,
                status='UNDER_REVIEW',
                actor_id=actor.pk,
                defaults={'note': 'Status keluhan dinormalisasi melalui migration Phase 7.'},
            )


def noop(apps, schema_editor):
    return


class Migration(migrations.Migration):
    dependencies = [
        ('marketplace', '0008_complaintevidence_complaintstatuslog_and_more'),
    ]

    operations = [
        migrations.RunPython(normalize_complaint_statuses, noop),
    ]
