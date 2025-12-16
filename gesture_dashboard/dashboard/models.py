from django.db import models

class Gesture(models.Model):
    gesture = models.CharField(max_length=100)
    timestamp = models.CharField(max_length=50)  # car tu as stocké comme texte

    class Meta:
        db_table = 'gestures'  # utilise ta table existante
        managed = False  # Django ne la modifie pas