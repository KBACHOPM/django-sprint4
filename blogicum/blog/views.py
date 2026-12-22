from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.views.decorators.http import require_http_methods, require_POST

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post, User


def published():
    return Q(
        is_published=True, pub_date__lte=now(), category__is_published=True,
    )


def post_list(queryset):
    return queryset.select_related(
        'author', 'category', 'location',
    ).annotate(comment_count=Count('comments')).order_by('-pub_date', '-pk')


def paginate(request, queryset):
    return Paginator(post_list(queryset), POSTS_BY_PAGE).get_page(
        request.GET.get('page'),
    )


def visible_post(request, post_id):
    visible = published()
    if request.user.is_authenticated:
        visible |= Q(author=request.user)
    return get_object_or_404(
        Post.objects.select_related('author', 'category', 'location')
        .filter(visible), pk=post_id,
    )


def index(request):
    return render(request, 'blog/index.html', {
        'page_obj': paginate(request, Post.objects.filter(published())),
    })


def post_detail(request, post_id):
    return render_post(request, visible_post(request, post_id), CommentForm())


def render_post(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post, 'form': form,
        'comments': post.comments.select_related('author'),
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    return render(request, 'blog/category.html', {
        'page_obj': paginate(request, category.posts.filter(published())),
        'category': category,
    })


def profile(request, username):
    user = get_object_or_404(User, username=username)
    queryset = user.posts.all()
    if request.user != user:
        queryset = queryset.filter(published())
    return render(request, 'blog/profile.html', {
        'profile': user, 'page_obj': paginate(request, queryset),
    })


@login_required
@require_http_methods(['GET', 'POST'])
def edit_profile(request):
    form = ProfileForm(
        request.POST if request.method == 'POST' else None,
        instance=request.user,
    )
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        return redirect('blog:profile', username=user.username)
    return render(request, 'blog/user.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST'])
def create_post(request):
    form = make_post_form(request)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


def make_post_form(request, post=None):
    if request.method == 'POST':
        return PostForm(request.POST, request.FILES, instance=post)
    return PostForm(instance=post)


@login_required
@require_http_methods(['GET', 'POST'])
def edit_post(request, post_id):
    post = visible_post(request, post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)
    form = make_post_form(request, post)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST'])
def delete_post(request, post_id):
    post = visible_post(request, post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {
        'form': PostForm(instance=post),
    })


@login_required
@require_POST
def add_comment(request, post_id):
    post = visible_post(request, post_id)
    form = CommentForm(request.POST)
    if not form.is_valid():
        return render_post(request, post, form)
    comment = form.save(commit=False)
    comment.post = post
    comment.author = request.user
    comment.save()
    return redirect('blog:post_detail', post_id=post_id)


@login_required
@require_http_methods(['GET', 'POST'])
def edit_comment(request, post_id, comment_id):
    post = visible_post(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(
        request.POST if request.method == 'POST' else None, instance=comment,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'comment': comment, 'form': form,
    })


@login_required
@require_http_methods(['GET', 'POST'])
def delete_comment(request, post_id, comment_id):
    post = visible_post(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
