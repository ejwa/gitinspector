# coding: utf-8
#
# Copyright © 2012-2026 Ejwa Hosting AB. All rights reserved.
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
import collections
import re
from . import languages

#What a line leaves open for the next one: the marker that ends the comment or string it stops in, and the brackets or
#the backslash that make the next line part of an expression. The last two are only followed where docstrings exist.
State = collections.namedtuple("State", ["closing", "is_comment", "brackets", "is_continued"])
NOTHING = State(None, False, 0, False)

__DOCSTRING_PREFIXES__ = ("", "r", "u", "ur")

#Only strings that end on the same line are skipped, and an apostrophe after a letter is part of a word. The languages
#where an apostrophe can also begin something else, like a lifetime, leave it out of their quotes.
__STRINGS__ = [("\"", "\"(?:\\\\.|[^\"\\\\])*\""), ("`", "`[^`]*`"),
               ("'", r"(?:(?<!\w)|\b[bfruBFRU]{1,2})'(?!'')(?:\\.|[^'\\])*'")]
__CHARACTER__ = r"'(?:\\.[^']*|[^'\\])'"

__patterns__ = {}

def __get_comment__(extension):
	return languages.get(extension).get("comment", {})

#A docstring takes the same quotes as any other string that goes over several lines.
def __has_docstrings__(comment):
	return "block" in comment and comment["block"][0] == comment["block"][1]

def __get_pattern__(extension):
	if extension not in __patterns__:
		comment = __get_comment__(extension)
		tokens = ["(?P<block>" + re.escape(comment["block"][0]) + ")"]

		if "line" in comment:
			tokens.append("(?P<line>" + re.escape(comment["line"]) + ")")
		if __has_docstrings__(comment):
			tokens.extend(["(?P<string>''')", r"(?P<bracket>[()\[\]{}])"])

		tokens.append(r"\\.")
		tokens.extend(string for (quote, string) in __STRINGS__ if quote in comment.get("quotes", "\"`'"))
		tokens.append(__CHARACTER__)
		__patterns__[extension] = re.compile("|".join(tokens))

	return __patterns__[extension]

#The quotes that end a docstring can be escaped, unlike the marker that ends a comment.
def __find_closing__(comment, closing, string, position):
	if not __has_docstrings__(comment):
		return string.find(closing, position)

	match = re.compile(r"(?:\\.|[^\\])*?(?=" + closing + ")").match(string, position)
	return match.end() if match else -1

def __handle_line_start__(state, comment, content):
	(opening, closing) = comment["block"]

	if state.closing:
		is_closed = content.startswith(closing)
		return (int(not is_closed or content.strip() == closing), NOTHING if is_closed else state)
	if content.startswith(opening):
		return (1, State(closing, True, 0, False))

	return (int(content.strip().startswith(comment["line"])), NOTHING)

#A line only counts as a comment when there is no code next to it.
def handle_comment_block(state, extension, content):
	comment = __get_comment__(extension)
	has_docstrings = __has_docstrings__(comment)
	string = content.strip()

	if comment.get("at_line_start"):
		return __handle_line_start__(state, comment, content)
	if not state.closing and not has_docstrings and ("block" not in comment or comment["block"][0] not in string):
		return (int("line" in comment and string.startswith(comment["line"])), NOTHING)

	(closing, is_comment, brackets, _) = state
	has_comment = has_code = is_continued = False
	position = 0

	while True:
		if closing:
			has_comment = has_comment or is_comment
			has_code = has_code or not is_comment
			end = __find_closing__(comment, closing, string, position)

			if end == -1:
				break

			position = end + len(closing)
			closing = None

		match = __get_pattern__(extension).search(string, position)
		token = match.lastgroup if match else "end"
		code = string[position:match.start() if match else None].strip()

		if token == "block":
			is_comment = not has_docstrings or (code.lower() in __DOCSTRING_PREFIXES__ and
			                                    not (has_code or brackets or state.is_continued))
			has_code = has_code or (code != "" and not (has_docstrings and is_comment))
			closing = comment["block"][1]
		else:
			has_code = has_code or code != "" or token not in ("line", "end")
			has_comment = has_comment or token == "line"

			if token in ("line", "end"):
				is_continued = token == "end" and string.endswith("\\")
				break
			elif token == "string":
				is_comment = False
				closing = match.group()
			elif token == "bracket":
				brackets = max(0, brackets + (1 if match.group() in "([{" else -1))

		position = match.end()

	return (int(has_comment and not has_code), State(closing, is_comment, brackets, is_continued))
