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
import re
from . import languages

#What the end of a line leaves the next line in the middle of.
NOTHING, EXPRESSION, STRING, COMMENT = range(4)

#Strings are only skipped when they end on the same line, as an apostrophe can also be part of a word or a lifetime.
__SKIPPED_TOKENS__ = r"""\\.|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`[^`]*`"""

__opening_patterns__ = {}

def __get_comment__(extension):
	return languages.get(extension).get("comment", {})

def __get_opening_pattern__(extension):
	if extension not in __opening_patterns__:
		comment = __get_comment__(extension)
		pattern = "(?P<block>" + re.escape(comment["block"][0]) + ")|"

		if "line" in comment:
			pattern += "(?P<line>" + re.escape(comment["line"]) + ")|"

		__opening_patterns__[extension] = re.compile(pattern + __SKIPPED_TOKENS__)

	return __opening_patterns__[extension]

#A marker that is part of a string or that follows a line comment does not open a block.
def __find_opening__(extension, string, position):
	if string.find(__get_comment__(extension)["block"][0], position) != -1:
		for match in __get_opening_pattern__(extension).finditer(string, position):
			if match.lastgroup is not None:
				return match.start() if match.lastgroup == "block" else -1

	return -1

def __get_state_after__(state, extension, string):
	comment = __get_comment__(extension)

	if "block" not in comment:
		return NOTHING

	(opening, closing) = comment["block"]

	if comment.get("at_line_start"):
		if state == COMMENT:
			return NOTHING if string.startswith(closing) else COMMENT
		return COMMENT if string.startswith(opening) else NOTHING

	#A docstring takes the same quotes as any other string, but it begins a line and is not part of an expression.
	is_quoted = opening == closing
	position = 0

	while True:
		if state not in (STRING, COMMENT):
			start = __find_opening__(extension, string, position)

			if start == -1:
				return EXPRESSION if is_quoted and string.rstrip().endswith(("(", "[", ",")) else NOTHING

			is_string = is_quoted and (state == EXPRESSION or string[:start].strip() not in ("", "r"))
			state = STRING if is_string else COMMENT
			position = start + len(opening)

		end = string.find(closing, position)

		if end == -1:
			return state

		state = NOTHING
		position = end + len(closing)

def is_comment(extension, string):
	comment = __get_comment__(extension)
	stripped = string.strip()

	if "block" in comment:
		(opening, closing) = comment["block"]

		if stripped.startswith(opening) or (opening != closing and stripped.endswith(closing)):
			return True
		if opening == closing and stripped.startswith("r" + opening):
			return True

	return "line" in comment and stripped.startswith(comment["line"])

def handle_comment_block(state, extension, content):
	next_state = __get_state_after__(state, extension, content)

	if state in (STRING, COMMENT):
		closing = __get_comment__(extension)["block"][1]
		comments = state == COMMENT and (next_state == COMMENT or content.strip().endswith(closing))
	else:
		comments = is_comment(extension, content)

	return (int(comments), next_state)
