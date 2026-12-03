
from django.test import TestCase, Client
from django.urls import reverse
from .models import Movie
from .utils import validate_movie, validate_movies_list


class MovieModelTests(TestCase):
    def test_movie_creation(self):
        movie = Movie.objects.create(
            title="Начало", director="Кристофер Нолан",
            year=2010, genre="Sci-Fi", rating=8.8
        )
        self.assertEqual(str(movie), "Начало (2010)")


class UtilsValidationTests(TestCase):
    def test_valid_movie(self):
        data = {"title": "A", "director": "B",
                "year": 2000, "genre": "C", "rating": 5.0}
        ok, err = validate_movie(data)
        self.assertTrue(ok)
        self.assertEqual(err, "")

    def test_invalid_year(self):
        data = {"title": "A", "director": "B",
                "year": 1800, "genre": "C", "rating": 5.0}
        ok, err = validate_movie(data)
        self.assertFalse(ok)
        self.assertIn("Год должен быть в диапазоне", err)


class ViewTests(TestCase):
    def test_add_movie_to_db(self):
        response = self.client.post(reverse('myapp:add_movie'), {
            'title': 'Тест', 'director': 'Тестов', 'year': 2023,
            'genre': 'Test', 'rating': 9.0, 'target': 'db'
        })
        self.assertEqual(response.status_code, 302)  # Редирект
        self.assertTrue(Movie.objects.filter(title='Тест').exists())
