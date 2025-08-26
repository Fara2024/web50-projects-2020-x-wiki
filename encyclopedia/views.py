import random
import markdown2
from django.shortcuts import render, redirect
from django.urls import reverse
from . import util

def index(request):
    """
    main page 
    """
    return render(request, "encyclopedia/index.html", {
        "entries": util.list_entries()
    })

def entry(request, title: str):
    """
    /wiki/TITLE –
     Markdown → HTML
    """
    content = util.get_entry(title)
    if content is None:
        return render(request, "encyclopedia/error.html", {
            "message": "Requested page was not found."
        }, status=404)

    html = markdown2.markdown(content)
    return render(request, "encyclopedia/entry.html", {
        "title": title,
        "content": html
    })

def search(request):
    """
    
    - (case-insensitive) →
    
    """
    q = (request.GET.get("q") or "").strip()
    if not q:
        return redirect("index")

    titles = util.list_entries()

    # exact match (case-insensitive)
    for t in titles:
        if t.lower() == q.lower():
            return redirect("entry", title=t)

    # substring matches (case-insensitive)
    results = [t for t in titles if q.lower() in t.lower()]
    return render(request, "encyclopedia/search.html", {
        "query": q,
        "results": results
    })

def new(request):
    """
    (case-insensitive) → 
    - 
    """
    if request.method == "POST":
        title = (request.POST.get("title") or "").strip()
        content = (request.POST.get("content") or "").strip()

        if not title or not content:
            return render(request, "encyclopedia/new.html", {
                "error": "Title and content are required.",
                "title_value": title,
                "content_value": content
            }, status=400)

        existing_lower = {t.lower() for t in util.list_entries()}
        if title.lower() in existing_lower:
            return render(request, "encyclopedia/new.html", {
                "error": "An entry with this title already exists.",
                "title_value": title,
                "content_value": content
            }, status=400)

        util.save_entry(title, content)
        return redirect("entry", title=title)

    return render(request, "encyclopedia/new.html")

def edit(request, title: str):
    """
    
    - GET: textarea  prefill
    - POST: storage and redirect
    """
    if request.method == "POST":
        content = request.POST.get("content") or ""
        util.save_entry(title, content)
        return redirect("entry", title=title)

    content = util.get_entry(title)
    if content is None:
        return render(request, "encyclopedia/error.html", {
            "message": "Requested page was not found."
        }, status=404)

    return render(request, "encyclopedia/edit.html", {
        "title": title,
        "content": content
    })

def random_page(request):
    """
    open an accidently page
    """
    titles = util.list_entries()
    if not titles:
        return redirect("index")
    return redirect("entry", title=random.choice(titles))
