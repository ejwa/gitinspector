# coding: utf-8
#
# Copyright © 2013-2026 Ejwa Hosting AB. All rights reserved.
#
# This file is part of gitinspector.
#
# gitinspector is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# gitinspector is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with gitinspector. If not, see <http://www.gnu.org/licenses/>.

from __future__ import unicode_literals
import os

try:
	import unittest2 as unittest
except ImportError:
	import unittest

import gitinspector.comment

def __test_extension__(commented_file, extension):
	base = os.path.dirname(os.path.realpath(__file__))
	commented = open(base + commented_file, "rb")
	lines = commented.readlines()
	commented.close()

	return sum(__comments_of__([i.decode("utf-8", "replace") for i in lines], extension))

def __comments_of__(lines, extension):
	state = gitinspector.comment.NOTHING
	counted = []

	for i in lines:
		(comments, state) = gitinspector.comment.handle_comment_block(state, extension, i)
		counted.append(comments)

	return counted

class TexFileTest(unittest.TestCase):
	def test(self):
		comment_counter = __test_extension__("/resources/commented_file.tex", "tex")
		self.assertEqual(comment_counter, 30)

class CppFileTest(unittest.TestCase):
	def test(self):
		comment_counter = __test_extension__("/resources/commented_file.cpp", "cpp")
		self.assertEqual(comment_counter, 25)

class RustFileTest(unittest.TestCase):
	def test(self):
		comment_counter = __test_extension__("/resources/commented_file.rs", "rs")
		self.assertEqual(comment_counter, 16)

class GroovyFileTest(unittest.TestCase):
	def test(self):
		comment_counter = __test_extension__("/resources/commented_file.groovy", "groovy")
		self.assertEqual(comment_counter, 14)

class DartFileTest(unittest.TestCase):
	def test(self):
		comment_counter = __test_extension__("/resources/commented_file.dart", "dart")
		self.assertEqual(comment_counter, 14)

class CsvFileTest(unittest.TestCase):
	def test(self):
		comment_counter = __test_extension__("/resources/commented_file.csv", "csv")
		self.assertEqual(comment_counter, 5)

class TsvFileTest(unittest.TestCase):
	def test(self):
		comment_counter = __test_extension__("/resources/commented_file.tsv", "tsv")
		self.assertEqual(comment_counter, 4)

class DocstringTest(unittest.TestCase):
	def test_every_line_of_a_docstring_is_a_comment(self):
		lines = ["def f():", "    \"\"\"First line.", "", "    # Last line.", "    \"\"\"", "    return 1"]
		self.assertEqual(__comments_of__(lines, "py"), [0, 1, 1, 1, 1, 0])

	def test_a_docstring_can_end_on_the_line_of_its_last_word_or_be_raw(self):
		self.assertEqual(__comments_of__(["\"\"\"One line.\"\"\"", "a = 1"], "py"), [1, 0])
		self.assertEqual(__comments_of__(["r\"\"\"First line.", "Last \\d line.\"\"\"", "a = 1"], "py"), [1, 1, 0])

	def test_any_other_string_is_code(self):
		self.assertEqual(__comments_of__(["a = \"\"\"first", "second", "\"\"\"", "b = 1"], "py"), [0, 0, 0, 0])
		self.assertEqual(__comments_of__(["a = \"\"\"first\"\"\"", "b = 1"], "py"), [0, 0])

	def test_the_lines_of_a_string_in_an_expression_are_code(self):
		string = ["    \"\"\"", "    SELECT 1", "    \"\"\""]

		for (before, after) in [("execute(", ")"), ("a = [", "]"), ("a = {", "}"), ("a = \\", ""), ("f(a, # b", ")")]:
			self.assertEqual(__comments_of__([before] + string + [after, "b = 1"], "py"), [0] * 6)

	def test_a_docstring_follows_a_comment_or_a_closed_expression(self):
		for before in ["# a,", "# a (", "f(\"(\")", "a = r'''('''"]:
			self.assertEqual(__comments_of__([before, "\"\"\"First line.", "Last line.\"\"\"", "b = 1"], "py")[1:], [1, 1, 0])

	def test_a_docstring_can_have_a_prefix_and_escaped_quotes(self):
		for prefix in ["r", "u", "U", "uR"]:
			self.assertEqual(__comments_of__([prefix + "\"\"\"First line.", "Last line.\"\"\"", "a = 1"], "py"), [1, 1, 0])

		self.assertEqual(__comments_of__(["\"\"\"First line. \\\"\"\"", "Last line.", "\"\"\"", "a = 1"], "py"), [1, 1, 1, 0])

	def test_quotes_after_a_line_comment_or_in_a_string_open_nothing(self):
		self.assertEqual(__comments_of__(["# a \"\"\" b", "a = 1"], "py"), [1, 0])
		self.assertEqual(__comments_of__(["a = '\"\"\"'", "b = 1"], "py"), [0, 0])

class CommentMarkerTest(unittest.TestCase):
	def test_a_marker_in_a_string_opens_no_comment(self):
		for quote in "\"'`":
			self.assertEqual(__comments_of__(["a(" + quote + "src/*.js" + quote + ");", "b();"], "js"), [0, 0])

		self.assertEqual(__comments_of__(["a(\"\\\"/*\");", "b();"], "js"), [0, 0])

	def test_a_marker_after_a_line_comment_or_a_backslash_opens_no_comment(self):
		self.assertEqual(__comments_of__(["a(); // src/*.js", "b();"], "js"), [0, 0])
		self.assertEqual(__comments_of__(["a.replace(/\\/*$/, b);", "c();"], "js"), [0, 0])

	def test_a_comment_opens_after_a_string_or_another_comment(self):
		self.assertEqual(__comments_of__(["a(\"/*\"); /* one", "two", "*/", "b();"], "js"), [0, 1, 1, 0])
		self.assertEqual(__comments_of__(["/* one */ /* two", "three */", "b();"], "js"), [1, 1, 0])

	def test_an_apostrophe_hides_no_comment(self):
		self.assertEqual(__comments_of__(["fn a(b: &'static str) { /* one", "two */", "}"], "rs"), [0, 1, 0])
		self.assertEqual(__comments_of__(["fn a(b: &'a str) { /* it's", "two */", "}"], "rs"), [0, 1, 0])
		self.assertEqual(__comments_of__(["<b>it's</b> {/* it's", "two", "*/}"], "jsx"), [0, 1, 0])
		self.assertEqual(__comments_of__(["<b>it's</b> <!-- it's", "two -->", "</b>"], "html"), [0, 1, 0])

	def test_a_quoted_character_hides_no_comment(self):
		self.assertEqual(__comments_of__(["a = '\"'; /* \"one", "two */", "b();"], "rs"), [0, 1, 0])
		self.assertEqual(__comments_of__(["a = '\"'; /* \"one", "two */", "b();"], "c"), [0, 1, 0])

	def test_a_line_with_code_on_it_is_code(self):
		self.assertEqual(__comments_of__(["/* one", "*/ if (a) { /* two", "three */", "}"], "js"), [1, 0, 1, 0])
		self.assertEqual(__comments_of__(["a(); /* one */", "/* one */ a();", "/* one */ // two"], "js"), [0, 0, 1])
		self.assertEqual(__comments_of__(["\"\"\"one\"\"\".strip()", "\"\"\"one\"\"\"  # two"], "py"), [0, 1])

	def test_a_line_is_counted_once(self):
		self.assertEqual(__comments_of__(["/*", "// one", "/* two", "*/", "a();"], "js"), [1, 1, 1, 1, 0])
