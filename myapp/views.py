from pathlib import Path

from django.contrib import messages
from django.db import IntegrityError
from django.http import Http404, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST
from django.db.models import Q

from .forms import MovieForm, MovieEditForm, UploadForm
from .models import Movie
from .utils import (
    DATA_DIR,
    dump_json,
    dump_xml,
    list_data_files,
    parse_file,
    parse_json,
    parse_xml,
    safe_filename,
    save_file,
    validate_movies_list,
)


def list_files(request):
    source = request.GET.get('source', 'files')
    context = {'source': source}

    if source == 'db':
        context['movies'] = Movie.objects.all()
    else:
        files = list_data_files()
        result = []
        for f in files:
            path = DATA_DIR / f['name']
            parsed, err = parse_file(path)
            result.append({
                'name': f['name'],
                'fmt': f['fmt'],
                'items': parsed or [],
                'error': err,
            })
        context['files'] = result

    return render(request, 'myapp/list_files.html', context)


def add_movie(request):
    if request.method == 'POST':
        form = MovieForm(request.POST)
        if form.is_valid():
            data = {
                'title': form.cleaned_data['title'],
                'director': form.cleaned_data['director'],
                'year': form.cleaned_data['year'],
                'genre': form.cleaned_data['genre'],
                'rating': form.cleaned_data['rating'],
            }
            target = form.cleaned_data['target']

            if target == 'db':
                exists = Movie.objects.filter(
                    title=data['title'],
                    director=data['director'],
                    year=data['year'],
                ).exists()
                if exists:
                    messages.error(
                        request, "⚠️ Такая запись уже существует в базе данных")
                    return render(request, 'myapp/add_movie.html', {'form': form})

                try:
                    Movie.objects.create(**data)
                except IntegrityError:
                    messages.error(
                        request, "⚠️ Дубликат (нарушено ограничение уникальности)")
                    return render(request, 'myapp/add_movie.html', {'form': form})

                messages.success(request, "Фильм сохранён в базу данных")
                return redirect(f"{reverse('myapp:list_files')}?source=db")

            fmt = target  # 'json' или 'xml'
            file_path = DATA_DIR / f"movies.{fmt}"
            existing = []

            if file_path.exists():
                parsed, err = parse_file(file_path)
                if err:
                    # Если файл есть, но он битый — не перезаписываем его!
                    messages.error(
                        request, f"Существующий файл {file_path.name} поврежден: {err}")
                    return render(request, 'myapp/add_movie.html', {'form': form})
                existing = parsed or []

            existing.append(data)
            ok, err = validate_movies_list(existing)
            if not ok:
                messages.error(request, f"Ошибка валидации: {err}")
                return render(request, 'myapp/add_movie.html', {'form': form})

            content = dump_json(
                existing) if fmt == 'json' else dump_xml(existing)
            try:
                save_file(file_path.name, content)
            except ValueError as e:
                messages.error(request, str(e))
                return render(request, 'myapp/add_movie.html', {'form': form})

            messages.success(request, f"Фильм сохранён в {file_path.name}")
            return redirect(f"{reverse('myapp:list_files')}?source=files")
    else:
        form = MovieForm()

    return render(request, 'myapp/add_movie.html', {'form': form})


def upload_file(request):
    if request.method == 'POST':
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded = form.cleaned_data['file']
            raw = uploaded.read()

            try:
                text = raw.decode('utf-8')
            except UnicodeDecodeError:
                messages.error(request, "Файл должен быть в кодировке UTF-8")
                return render(request, 'myapp/upload.html', {'form': form})

            ext = Path(uploaded.name).suffix.lower()
            parsed, err = parse_json(
                text) if ext == '.json' else parse_xml(text)
            if parsed is None:
                messages.error(request, f"Файл отклонён: {err}")
                return render(request, 'myapp/upload.html', {'form': form})

            filename = safe_filename(uploaded.name)
            try:
                save_file(filename, text)
            except ValueError as e:
                messages.error(request, str(e))
                return render(request, 'myapp/upload.html', {'form': form})

            messages.success(
                request,
                f"Файл загружен как {filename} ({len(parsed)} фильмов)"
            )
            return redirect(f"{reverse('myapp:list_files')}?source=files")
    else:
        form = UploadForm()

    return render(request, 'myapp/upload.html', {'form': form})


def delete_file(request, filename):
    if request.method != 'POST':
        raise Http404
    safe_name = Path(filename).name
    path = DATA_DIR / safe_name
    if DATA_DIR.resolve() not in path.resolve().parents or not path.exists():
        messages.error(request, "Файл не найден")
    else:
        path.unlink()
        messages.success(request, f"Файл {safe_name} удалён")
    return redirect(f"{reverse('myapp:list_files')}?source=files")


@require_GET
def ajax_search(request):
    query = request.GET.get('q', '').strip()
    qs = Movie.objects.all()
    if query:
        qs = qs.filter(
            Q(title__icontains=query) |
            Q(director__icontains=query) |
            Q(genre__icontains=query)
        )

    data = [
        {
            'id': m.id,
            'title': m.title,
            'director': m.director,
            'year': m.year,
            'genre': m.genre,
            'rating': m.rating,
        }
        for m in qs
    ]
    return JsonResponse({'movies': data, 'count': len(data)})


def edit_movie(request, pk):
    movie = get_object_or_404(Movie, pk=pk)
    if request.method == 'POST':
        form = MovieEditForm(request.POST, instance=movie)
        if form.is_valid():
            new_data = form.cleaned_data
            dup = Movie.objects.filter(
                title=new_data['title'],
                director=new_data['director'],
                year=new_data['year'],
            ).exclude(pk=movie.pk).exists()

            if dup:
                messages.error(request, "Такая запись уже существует")
                return render(request, 'myapp/edit_movie.html', {'form': form, 'movie': movie})

            form.save()
            messages.success(request, "Запись обновлена")
            return redirect(f"{reverse('myapp:list_files')}?source=db")
    else:
        form = MovieEditForm(instance=movie)

    return render(request, 'myapp/edit_movie.html', {'form': form, 'movie': movie})


@require_POST
def delete_movie(request, pk):
    movie = get_object_or_404(Movie, pk=pk)
    movie.delete()
    messages.success(request, "Запись удалена")
    return redirect(f"{reverse('myapp:list_files')}?source=db")
