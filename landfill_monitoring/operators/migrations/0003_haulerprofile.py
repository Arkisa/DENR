import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('operators', '0002_slfprofile_created_by'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='HaulerProfile',
            fields=[
                ('operator_id', models.CharField(max_length=30, primary_key=True, serialize=False)),
                ('name_of_operator', models.CharField(max_length=255)),
                ('date_established', models.DateField()),
                ('address', models.TextField()),
                ('email_address', models.CharField(max_length=255)),
                ('contact_number', models.CharField(max_length=30)),
                ('latitude', models.DecimalField(decimal_places=7, max_digits=10)),
                ('longitude', models.DecimalField(decimal_places=7, max_digits=10)),
                ('ceo_owner_president', models.CharField(max_length=255)),
                ('pco_authorized_person', models.CharField(max_length=255)),
                ('date_of_registration', models.DateField()),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='hauler_profiles', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'hauler_profiles',
            },
        ),
    ]