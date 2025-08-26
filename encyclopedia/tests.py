from django.test import TestCase

# Create your tests here.
import os
import re
import shutil
import tempfile

from django.test import TestCase, Client, override_settings
from django.urls import reverse

from . import util


class MediaRootIsolatedTestCase(TestCase):
    """
    every test is temporary isolate and run on MEDIA_ROOT untill 
    do not effect on util.save_entry/get_entry
    """

    def setUp(self):
        self._tmpdir = tempfile.mkdtemp(prefix="wiki-tests-")
        self._override = override_settings(MEDIA_ROOT=self._tmpdir)
        self._override.enable()
        self.client = Client()

        # be sure about directory'entries'
        os.makedirs(os.path.join(self._tmpdir, "entries"), exist_ok=True)

    def tearDown(self):
        self._override.disable()
        shutil.rmtree(self._tmpdir, ignore_errors=True)


class WikiViewsTests(MediaRootIsolatedTestCase):
    def test_index_lists_links(self):
        util.save_entry("Python", "# Title\nHello")
        util.save_entry("HTML", "# Title\nHello")
        res = self.client.get(reverse("index"))
        self.assertEqual(res.status_code, 200)
        # we should see every link 'entery'
        self.assertContains(res, reverse("entry", args=["Python"]))
        self.assertContains(res, reverse("entry", args=["HTML"]))

    def test_entry_existing_renders_markdown(self):
        util.save_entry("Markdown", "# Heading\n**bold** and a [link](https://example.com)")
        res = self.client.get(reverse("entry", args=["Markdown"]))
        self.assertEqual(res.status_code, 200)
        # title page
        self.assertContains(res, "<h1>Markdown</h1>", html=True)
        # Markdown → HTML at least <p> or <strong> 
        self.assertRegex(res.content.decode(), r"<(p|strong|a|h1|h2)[^>]*>")

    def test_entry_not_found(self):
        res = self.client.get(reverse("entry", args=["Nope"]))
        self.assertEqual(res.status_code, 404)
        self.assertContains(res, "Not Found", status_code=404)

    def test_search_exact_redirects(self):
        util.save_entry("Python", "content")
        res = self.client.get(reverse("search"), {"q": "Python"})
        # should redirect to page Entry
        self.assertEqual(res.status_code, 302)
        self.assertTrue(res["Location"].endswith(reverse("entry", args=["Python"])))

    def test_search_substring_results(self):
        util.save_entry("Python", "content")
        util.save_entry("HTML", "content")
        res = self.client.get(reverse("search"), {"q": "tho"})  # sub ytho
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Python")
        # click on link
        self.assertContains(res, reverse("entry", args=["Python"]))

    def test_new_page_create_and_duplicate_blocked(self):
        # 
        res = self.client.post(reverse("new"), {"title": "NewPage", "content": "Hello"}, follow=True)
        self.assertEqual(res.redirect_chain[-1][0], reverse("entry", args=["NewPage"]))
        self.assertEqual(util.get_entry("NewPage"), "Hello")

        # (case-insensitive)
        res2 = self.client.post(reverse("new"), {"title": "newpage", "content": "X"})
        self.assertEqual(res2.status_code, 400)
        self.assertContains(res2, "already exists")

    def test_edit_page_prefill_and_save(self):
        util.save_entry("EditMe", "Old")
        # GET: textarea should fill with current things
        res_get = self.client.get(reverse("edit", args=["EditMe"]))
        self.assertEqual(res_get.status_code, 200)
        self.assertContains(res_get, ">Old<")

        # POST: storage changes
        res_post = self.client.post(reverse("edit", args=["EditMe"]), {"content": "New Content"})
        self.assertEqual(res_post.status_code, 302)
        self.assertEqual(util.get_entry("EditMe"), "New Content")

    def test_random_page_redirects(self):
        util.save_entry("A", "x")
        util.save_entry("B", "y")
        res = self.client.get(reverse("random"))
        self.assertEqual(res.status_code, 302)
        # destination will be /wiki/<TITLE> 
        self.assertRegex(res["Location"], r"/wiki/[A-Za-z0-9_\- %]+/?$")
