from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('secmatrix', '0046_personal_access_token'),
    ]

    operations = [
        migrations.AlterField(
            model_name='personalaccesstoken',
            name='token_prefix',
            field=models.CharField(default='', max_length=20),
        ),
    ]
