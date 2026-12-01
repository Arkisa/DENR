from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='SlfProfile',
            fields=[
                ('name_of_operator', models.CharField(max_length=255)),
                ('operator_id', models.CharField(max_length=30, primary_key=True, serialize=False)),
                ('client_type', models.CharField(max_length=100)),
                ('address', models.TextField()),
                ('date_established', models.DateField()),
                ('email_address', models.CharField(max_length=255)),
                ('contact_number', models.CharField(max_length=30)),
                ('latitude', models.DecimalField(decimal_places=7, max_digits=10)),
                ('longitude', models.DecimalField(decimal_places=7, max_digits=10)),
                ('ceo_owner_president', models.CharField(max_length=255)),
                ('pco_authorized_representative', models.CharField(max_length=255)),
                ('date_of_registration', models.DateField()),
            ],
            options={
                'db_table': 'slf_profiles',
            },
        ),
    ]