from django.db import models

class User(models.Model):
    username = models.CharField(max_length=150, unique=True)
    full_name = models.CharField(max_length=255)
    email_id = models.EmailField(unique=True)
    business_unit = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.full_name


class DataSource(models.Model):
    type = models.CharField(max_length=255)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="owned_data_sources")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.type


class Control(models.Model):
    control_name = models.CharField(max_length=255)
    data_source = models.ForeignKey(DataSource, on_delete=models.CASCADE, related_name="controls")
    frequency = models.CharField(max_length=100)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="owned_controls")
    assessor = models.ForeignKey(User, on_delete=models.CASCADE, related_name="assessed_controls")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.control_name


class ControlAssessment(models.Model):
    control = models.ForeignKey(Control, on_delete=models.CASCADE, related_name="assessments")
    status = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.control.control_name} - {self.status}"


# Many-to-many relationships
User.add_to_class('controls', models.ManyToManyField(Control, related_name="users"))
User.add_to_class('data_sources', models.ManyToManyField(DataSource, related_name="users"))
ControlAssessment.add_to_class('controls', models.ManyToManyField(Control, related_name="assessments_many"))
