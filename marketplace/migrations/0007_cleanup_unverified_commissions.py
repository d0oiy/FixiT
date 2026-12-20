from django.db import migrations


def remove_unverified_commissions(apps, schema_editor):
    Commission = apps.get_model('marketplace', 'Commission')
    for commission in Commission.objects.select_related('booking__payment').iterator():
        payment = getattr(commission.booking, 'payment', None)
        if payment is None or payment.status != 'VERIFIED':
            commission.delete()


def noop(apps, schema_editor):
    return


class Migration(migrations.Migration):
    dependencies = [
        ('marketplace', '0006_alter_booking_damage_photo_and_more'),
    ]

    operations = [
        migrations.RunPython(remove_unverified_commissions, noop),
    ]
