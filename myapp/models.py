from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Movie(models.Model):
    title = models.CharField(max_length=200)
    director = models.CharField(max_length=150)
    year = models.PositiveIntegerField(
        validators=[MinValueValidator(1888), MaxValueValidator(2100)]
    )
    genre = models.CharField(max_length=100)
    rating = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(10.0)]
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-year', 'title')
        constraints = [
            models.UniqueConstraint(
                fields=['title', 'director', 'year'],
                name='unique_movie',
            )
        ]

    def __str__(self):
        return f"{self.title} ({self.year})"

    def to_dict(self):
        return {
            'title': self.title,
            'director': self.director,
            'year': self.year,
            'genre': self.genre,
            'rating': self.rating,
        }
