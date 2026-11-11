from django import forms
from django.core.validators import MinValueValidator, MaxValueValidator
from .models import Movie


class MovieForm(forms.Form):
    title = forms.CharField(
        max_length=200,
        label="Название",
        widget=forms.TextInput(
            attrs={'class': 'form-control', 'placeholder': 'Например: Начало'}),
    )
    director = forms.CharField(
        max_length=150,
        label="Режиссёр",
        widget=forms.TextInput(
            attrs={'class': 'form-control', 'placeholder': 'Кристофер Нолан'}),
    )
    year = forms.IntegerField(
        label="Год",
        validators=[MinValueValidator(1888), MaxValueValidator(2100)],
        widget=forms.NumberInput(
            attrs={'class': 'form-control', 'placeholder': '2010'}),
    )
    genre = forms.CharField(
        max_length=100,
        label="Жанр",
        widget=forms.TextInput(
            attrs={'class': 'form-control', 'placeholder': 'Sci-Fi'}),
    )
    rating = forms.FloatField(
        label="Рейтинг (0–10)",
        validators=[MinValueValidator(0.0), MaxValueValidator(10.0)],
        widget=forms.NumberInput(
            attrs={'class': 'form-control', 'step': '0.1', 'placeholder': '8.8'}),
    )
    target = forms.ChoiceField(
        choices=[
            ('db', 'База данных'),
            ('json', 'Файл JSON'),
            ('xml', 'Файл XML'),
        ],
        label="Куда сохранить",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def clean_title(self):
        v = self.cleaned_data['title'].strip()
        if not v:
            raise forms.ValidationError("Название не может быть пустым")
        return v

    def clean_director(self):
        v = self.cleaned_data['director'].strip()
        if not v:
            raise forms.ValidationError("Режиссёр не может быть пустым")
        return v

    def clean_genre(self):
        v = self.cleaned_data['genre'].strip()
        if not v:
            raise forms.ValidationError("Жанр не может быть пустым")
        return v


class MovieEditForm(forms.ModelForm):
    class Meta:
        model = Movie
        fields = ['title', 'director', 'year', 'genre', 'rating']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'director': forms.TextInput(attrs={'class': 'form-control'}),
            'year': forms.NumberInput(attrs={'class': 'form-control'}),
            'genre': forms.TextInput(attrs={'class': 'form-control'}),
            'rating': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
        }
        labels = {
            'title': 'Название',
            'director': 'Режиссёр',
            'year': 'Год',
            'genre': 'Жанр',
            'rating': 'Рейтинг (0–10)',
        }


class UploadForm(forms.Form):
    file = forms.FileField(
        label="Файл JSON/XML",
        widget=forms.ClearableFileInput(
            attrs={'class': 'form-control', 'accept': '.json,.xml'}
        ),
    )

    def clean_file(self):
        f = self.cleaned_data['file']
        if f.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Файл слишком большой (макс. 5 МБ)")
        name = f.name.lower()
        if not (name.endswith('.json') or name.endswith('.xml')):
            raise forms.ValidationError(
                "Допустимы только файлы .json или .xml")
        return f
