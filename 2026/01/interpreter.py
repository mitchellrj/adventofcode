import enum
import io
import re
import sys
from typing import NamedTuple, Sequence, cast

tokenizer = re.compile(r' ( |\n |\t |\n\t|\n\n|\t\n)|\t (  | \t| \n|\t |\t\t)|\t\t( |\t)|\n(  | \t| \n|\t |\t\t|\t\n|\n\n)|\t\n(  | \t|\t |\t\t)')
label_pattern = re.compile(r'^[ \t]+')
number_pattern = re.compile(r'^[ \t]+')
comment_pattern = re.compile(r'^[^\s]+')


class InterpreterAssumptions:
	CONDITIONAL_JUMP_POPS_TEST_FROM_STACK = False
	HEAP_READ_POPS_ADDRESS_FROM_STACK = False
	HEAP_WRITE_POPS_ADDRESS_FROM_STACK = False
	HEAP_WRITE_POPS_VALUE_FROM_STACK = False
	NUMBER_WITH_SIGN_ONLY_IS_ZERO = True
	OUTPUT_NUMBER_POPS_VALUE_FROM_STACK = False
	OUTPUT_CHAR_POPS_VALUE_FROM_STACK = False
	READ_NUMBER_POPS_ADDRESS_FROM_STACK = False
	READ_CHAR_POPS_ADDRESS_FROM_STACK = False
	COPY_ZERO_INDEXED = True


class Command(enum.Enum):
	PUSH = 'push'
	DUPLICATE = 'duplicate'
	COPY = 'copy'
	SWAP = 'swap'
	DISCARD = 'discard'
	ADD = 'add'
	SUBTRACT = 'subtract'
	MULTIPLY = 'multiply'
	DIVIDE = 'divide'
	MODULO = 'modulo'
	STORE = 'store'
	RETRIEVE = 'retrieve'
	MARK = 'mark'
	CALL = 'call'
	JUMP = 'jump'
	JUMP_IF_ZERO = 'jump_if_zero'
	JUMP_IF_NEGATIVE = 'jump_if_negative'
	RETURN = 'return'
	END = 'end'
	OUTPUT_CHAR = 'output_char'
	OUTPUT_NUMBER = 'output_number'
	READ_CHAR = 'read_char'
	READ_NUMBER = 'read_number'

COMMAND_LOOKUP = {
	'  ': Command.PUSH,
	' \n ': Command.DUPLICATE,
	' \t ': Command.COPY,
	' \n\t': Command.SWAP,
	' \n\n': Command.DISCARD,
	'\t   ': Command.ADD,
	'\t  \t': Command.SUBTRACT,
	'\t  \n': Command.MULTIPLY,
	'\t \t ': Command.DIVIDE,
	'\t \t\t': Command.MODULO,
	'\t\t ': Command.STORE,
	'\t\t\t': Command.RETRIEVE,
	'\n  ': Command.MARK,
	'\n \t': Command.CALL,
	'\n \n': Command.JUMP,
	'\n\t ': Command.JUMP_IF_ZERO,
	'\n\t\t': Command.JUMP_IF_NEGATIVE,
	'\n\t\n': Command.RETURN,
	'\n\n\n': Command.END,
	'\t\n  ': Command.OUTPUT_CHAR,
	'\t\n \t': Command.OUTPUT_NUMBER,
	'\t\n\t\n': Command.READ_CHAR,
	'\t\n\t\t': Command.READ_NUMBER
}


MAX_COMMAND_LENGTH = max(len(k) for k in COMMAND_LOOKUP.keys())
NEEDS_LABEL = frozenset([Command.MARK, Command.CALL, Command.JUMP, Command.JUMP_IF_ZERO, Command.JUMP_IF_NEGATIVE])
NEEDS_NUMBER = frozenset([Command.PUSH, Command.COPY])
DEFAULT_MAX_STACK_SIZE = 100
DEFAULT_MAX_HEAP_SIZE = 10000
DEFAULT_MAX_STEPS = 1000000000


Number = int
Label = int

TokenType = enum.Enum('TokenType', ['COMMAND', 'LABEL', 'NUMBER', 'COMMENT'])
class Token(NamedTuple):
	type: TokenType
	value: Command | Label | Number | str
	line: int
	column: int

	def __str__(self) -> str:
		val = self.value
		if self.type == TokenType.COMMAND:
			val = str(self.value.value)
		return f'{self.line:03d}:{self.column:03d}\t{self.type}\t{val}'


# Comments can appear within any command, label, or number, but
# I want fidelity of position when it comes to reporting line and column
# numbers, so I will consume comments as part of the other functions.
def consume_comment(text: str, line: int=1, column: int=1) -> tuple[Sequence[Token], int]:
	match = comment_pattern.match(text)
	if match:
		return [Token(TokenType.COMMENT, match.group(0), line, column)], len(match.group(0))
	return [], 0


def consume_command(text: str, line: int=1, column: int=1) -> tuple[Sequence[Token], int]:
	command_match = None
	consumed = 0
	total_comment_consumed = 0
	value = ''
	tokens: list[Token] = []
	comment_line = line
	comment_column = column
	while consumed < len(text) and len(value) < MAX_COMMAND_LENGTH:
		match = re.match(r'^\s+', text[consumed:])
		if match:
			consumed += len(match.group(0))
			value = value + match.group(0)
		command_match = tokenizer.match(value)
		if command_match:
			# We have a complete command token
			try:
				command = COMMAND_LOOKUP[command_match.group(0)]
			except KeyError:
				# Should never hit this given the tokenizer
				raise SyntaxError(f'Invalid command at line {line}, column {column}')
			tokens.insert(0, Token(TokenType.COMMAND, command, line, column))
			return tokens, total_comment_consumed + len(command_match.group(0))
		comment_tokens, comment_consumed = consume_comment(text[consumed:], comment_line, comment_column)
		comment_line += text[consumed:consumed + comment_consumed].count('\n')
		comment_column = 1 + comment_consumed - abs(text[consumed:consumed + comment_consumed].rfind('\n'))
		consumed += comment_consumed
		total_comment_consumed += comment_consumed
		tokens.extend(comment_tokens)
	raise SyntaxError(f'Command expected at line {line}, column {column}, found `{repr(value)}`')


def consume_label(text: str, line: int=1, column: int=1) -> tuple[Sequence[Token], int]:
	match = label_pattern.match(text)
	consumed = 0
	value = ''
	tokens: list[Token] = []
	while match:
		value += match.group(0)
		consumed += len(match.group(0))
		# we can assume comments within the label are in line because labels are terminted by LF.
		comment_tokens, comment_consumed = consume_comment(text[consumed:], line, column + consumed)
		consumed += comment_consumed
		tokens.extend(comment_tokens)
		match = label_pattern.match(text[consumed:])
	consumed += 1 # consume the LF that terminates the label
	if value:
		value = int(value.replace(' ', '0').replace('\t', '1'), 2)
		tokens.insert(0, Token(TokenType.LABEL, value, line, column))
		return tokens, consumed
	raise SyntaxError(f'Label expected at line {line}, column {column}, found `{repr(value)}`')


def consume_number(text: str, line: int=1, column: int=1) -> tuple[Sequence[Token], int]:
	match = number_pattern.match(text)
	consumed = 0
	value = ''
	tokens: list[Token] = []
	while match:
		value += match.group(0)
		consumed += len(match.group(0))
		# we can assume comments within the label are in line because labels are terminted by LF.
		comment_tokens, comment_consumed = consume_comment(text[consumed:], line, column + consumed)
		consumed += comment_consumed
		tokens.extend(comment_tokens)
		match = number_pattern.match(text[consumed:])
	consumed += 1 # consume the LF that terminates the number
	if value:
		sign = 1 if value.startswith(' ') else -1
		value = value[1:].replace(' ', '0').replace('\t', '1')
		if not len(value):
			if InterpreterAssumptions.NUMBER_WITH_SIGN_ONLY_IS_ZERO:
				value = '0'
			else:
				raise SyntaxError(f'Number expected at line {line}, column {column}, found `{repr(value)}`')
		value = int(value, 2) * sign
		return [Token(TokenType.NUMBER, value, line, column)], consumed
	raise SyntaxError(f'Number expected at line {line}, column {column}, found `{repr(value)}`')


def parse(program_text: str) -> list[Token]:
	program: list[Token] = []
	line = 1
	column = 1
	has_end_command = False
	while program_text:
		tokens, consumed = consume_command(program_text, line, column)
		program.extend(tokens)
		line += program_text[:consumed].count('\n')
		column = 1 + len(program_text[:consumed]) - abs(program_text[:consumed].rfind('\n'))
		program_text = program_text[consumed:]

		# command token will always be the first token
		if tokens[0].value in NEEDS_LABEL:
			label_tokens, consumed = consume_label(program_text, line, column)
			program.extend(label_tokens)
			line += program_text[:consumed].count('\n')
			column = 1 + len(program_text[:consumed]) - abs(program_text[:consumed].rfind('\n'))
			program_text = program_text[consumed:]
		elif tokens[0].value in NEEDS_NUMBER:
			number_tokens, consumed = consume_number(program_text, line, column)
			program.extend(number_tokens)
			line += program_text[:consumed].count('\n')
			column = 1 + len(program_text[:consumed]) - abs(program_text[:consumed].rfind('\n'))
			program_text = program_text[consumed:]
		if tokens[0].value == Command.END:
			has_end_command = True

		comment_tokens, consumed = consume_comment(program_text, line, column)
		program.extend(comment_tokens)
		line += program_text[:consumed].count('\n')
		column = 1 + len(program_text[:consumed]) - abs(program_text[:consumed].rfind('\n'))
		program_text = program_text[consumed:]

	if not has_end_command:
		raise SyntaxError(f'Program must end with an END (\\n\\n\\n) command')

	return program


def execute(program: list[Token], stdin: io.TextIOWrapper=sys.stdin, stdout: io.TextIOWrapper=sys.stdout, stderr: io.TextIOWrapper=sys.stderr, max_stack_size: int=DEFAULT_MAX_STACK_SIZE, max_heap_size: int=DEFAULT_MAX_HEAP_SIZE, max_steps: int=DEFAULT_MAX_STEPS, trace=False):
	labels: dict[Label, int] = {}
	stack: list[int] = []
	heap: list[int] = []
	program_index = 0
	steps = 0

	# build label index
	for index, token in enumerate(program):
		if token.type == TokenType.COMMAND and token.value == Command.MARK:
			label_token = program[index + 1]
			if label_token.type != TokenType.LABEL:
				# We should never hit this after successful parsing
				raise RuntimeError(f'Expected label after MARK command at index {index + 1}')
			labels[cast(Label, label_token.value)] = index + 2
			if trace:
				print(f'LABEL {label_token.value} defined at {repr(token)}', file=stderr)

	while steps < max_steps:
		token = program[program_index]
		if token.type == TokenType.COMMAND:
			if token.value == Command.PUSH:
				program_index += 1
				number_token = program[program_index]
				if number_token.type != TokenType.NUMBER:
					raise RuntimeError(f'Expected number after PUSH command at {repr(token)}')
				stack.insert(0, cast(int, number_token.value))
				if trace:
					print(f'STEP {steps}: PUSH {repr(number_token.value)} -> STACK: {repr(stack)}', file=stderr)
				if len(stack) > max_stack_size:
					raise RuntimeError(f'Stack overflow: exceeded max stack size of {max_stack_size}')
			elif token.value == Command.DUPLICATE:
				if not stack:
					raise RuntimeError(f'Stack underflow: cannot duplicate from empty stack at {repr(token)}')
				stack.insert(0, stack[0])
				if trace:
					print(f'STEP {steps}: DUPLICATE -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.COPY:
				program_index += 1
				number_token = program[program_index]
				if number_token.type != TokenType.NUMBER:
					raise RuntimeError(f'Expected number after COPY command at {repr(token)}')
				index = cast(int, number_token.value)
				if index < 0 or index >= len(stack):
					raise RuntimeError(f'Invalid stack index {index} for COPY command at {repr(token)}')
				if not InterpreterAssumptions.COPY_ZERO_INDEXED:
					index += 1
				stack.insert(0, stack[index])
				if trace:
					print(f'STEP {steps}: COPY {repr(number_token.value)} -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.SWAP:
				if len(stack) < 2:
					raise RuntimeError(f'Stack underflow: cannot swap top two elements of stack at {repr(token)}')
				stack[0], stack[1] = stack[1], stack[0]
				if trace:
					print(f'STEP {steps}: SWAP -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.DISCARD:
				if not stack:
					raise RuntimeError(f'Stack underflow: cannot discard from empty stack at {repr(token)}')
				stack.pop(0)
				if trace:
					print(f'STEP {steps}: DISCARD -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.ADD:
				if len(stack) < 2:
					raise RuntimeError(f'Stack underflow: cannot add top two elements of stack at {repr(token)}')
				a = stack.pop(0)
				b = stack.pop(0)
				stack.insert(0, a + b)
				if trace:
					print(f'STEP {steps}: ADD -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.SUBTRACT:
				if len(stack) < 2:
					raise RuntimeError(f'Stack underflow: cannot subtract top two elements of stack at {repr(token)}')
				a = stack.pop(0)
				b = stack.pop(0)
				stack.insert(0, b - a)
				if trace:
					print(f'STEP {steps}: SUBTRACT -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.MULTIPLY:
				if len(stack) < 2:
					raise RuntimeError(f'Stack underflow: cannot multiply top two elements of stack at {repr(token)}')
				a = stack.pop(0)
				b = stack.pop(0)
				stack.insert(0, a * b)
				if trace:
					print(f'STEP {steps}: MULTIPLY -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.DIVIDE:
				if len(stack) < 2:
					raise RuntimeError(f'Stack underflow: cannot divide top two elements of stack at {repr(token)}')
				a = stack.pop(0)
				b = stack.pop(0)
				if a == 0:
					raise RuntimeError(f'Division by zero at index {program_index}')
				stack.insert(0, b // a)
				if trace:
					print(f'STEP {steps}: DIVIDE -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.MODULO:
				if len(stack) < 2:
					raise RuntimeError(f'Stack underflow: cannot modulo top two elements of stack at {repr(token)}')
				a = stack.pop(0)
				b = stack.pop(0)
				if a == 0:
					raise RuntimeError(f'Modulo by zero at index {program_index}')
				stack.insert(0, b % a)
				if trace:
					print(f'STEP {steps}: MODULO -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.STORE:
				if len(stack) < 2:
					raise RuntimeError(f'Stack underflow: cannot store top two elements of stack at {repr(token)}')
				if InterpreterAssumptions.HEAP_WRITE_POPS_VALUE_FROM_STACK:
					value = stack.pop(0)
					if InterpreterAssumptions.HEAP_WRITE_POPS_ADDRESS_FROM_STACK:
						address = stack.pop(0)
					else:
						address = stack[0]
				else:
					value = stack[0]
					if InterpreterAssumptions.HEAP_WRITE_POPS_ADDRESS_FROM_STACK:
						address = stack.pop(1)
					else:
						address = stack[1]
				if address < 0 or address >= max_heap_size:
					raise RuntimeError(f'Invalid heap address {address} for STORE command at {repr(token)}')
				if address >= len(heap):
					heap.extend([0] * (address - len(heap) + 1))
				heap[address] = value
				if trace:
					print(f'STEP {steps}: STORE value {value} at address {address} -> HEAP: {repr(heap)}', file=stderr)
			elif token.value == Command.RETRIEVE:
				if not stack:
					raise RuntimeError(f'Stack underflow: cannot retrieve from empty stack at {repr(token)}')
				if InterpreterAssumptions.HEAP_READ_POPS_ADDRESS_FROM_STACK:
					address = stack.pop(0)
				else:
					address = stack[0]
				if address < 0 or address >= len(heap):
					raise RuntimeError(f'Invalid heap address {address} for RETRIEVE command at {repr(token)}')
				stack.insert(0, heap[address])
				if trace:
					print(f'STEP {steps}: RETRIEVE value {heap[address]} from address {address} -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.MARK:
				program_index += 1
				label_token = program[program_index]
				if label_token.type != TokenType.LABEL:
					raise RuntimeError(f'Expected label after MARK command at {repr(token)}')
			elif token.value == Command.CALL:
				program_index += 1
				label_token = program[program_index]
				if label_token.type != TokenType.LABEL:
					raise RuntimeError(f'Expected label after CALL command at {repr(token)}')
				if label_token.value not in labels:
					raise RuntimeError(f'Undefined label {label_token.value} for CALL command at {repr(token)}')
				stack.insert(0, program_index + 1)
				program_index = labels[label_token.value] - 1
				if trace:
					print(f'STEP {steps}: CALL label {label_token.value} -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.JUMP:
				program_index += 1
				label_token = program[program_index]
				if label_token.type != TokenType.LABEL:
					raise RuntimeError(f'Expected label after JUMP command at {repr(token)}')
				if label_token.value not in labels:
					raise RuntimeError(f'Undefined label {label_token.value} for JUMP command at {repr(token)}')
				program_index = labels[label_token.value] - 1
				if trace:
					print(f'STEP {steps}: JUMP label {label_token.value} -> PROGRAM INDEX: {program_index}', file=stderr)
			elif token.value == Command.JUMP_IF_ZERO:
				if not stack:
					raise RuntimeError(f'Stack underflow: cannot jump if zero from empty stack at {repr(token)}')
				if InterpreterAssumptions.CONDITIONAL_JUMP_POPS_TEST_FROM_STACK:
					value = stack.pop(0)
				else:
					value = stack[0]
				program_index += 1
				label_token = program[program_index]
				if label_token.type != TokenType.LABEL:
					raise RuntimeError(f'Expected label after JUMP_IF_ZERO command at {repr(token)}')
				if value == 0:
					if label_token.value not in labels:
						raise RuntimeError(f'Undefined label {label_token.value} for JUMP_IF_ZERO command at {repr(token)}')
					if trace:
						print(f'STEP {steps}: JUMP_IF_ZERO label {label_token.value} -> PROGRAM INDEX: {program_index}', file=stderr)
					program_index = labels[label_token.value] - 1
				elif trace:
					print(f'STEP {steps}: JUMP_IF_ZERO not taken (value={value}) -> PROGRAM INDEX: {program_index}', file=stderr)
			elif token.value == Command.JUMP_IF_NEGATIVE:
				if not stack:
					raise RuntimeError(f'Stack underflow: cannot jump if negative from empty stack at {repr(token)}')
				if InterpreterAssumptions.CONDITIONAL_JUMP_POPS_TEST_FROM_STACK:
					value = stack.pop(0)
				else:
					value = stack[0]
				program_index += 1
				label_token = program[program_index]
				if label_token.type != TokenType.LABEL:
					raise RuntimeError(f'Expected label after JUMP_IF_NEGATIVE command at {repr(token)}')
				if value < 0:
					if label_token.value not in labels:
						raise RuntimeError(f'Undefined label {label_token.value} for JUMP_IF_NEGATIVE command at {repr(token)}')
					if trace:
						print(f'STEP {steps}: JUMP_IF_NEGATIVE label {label_token.value} -> PROGRAM INDEX: {program_index}', file=stderr)
					program_index = labels[label_token.value] - 1
				elif trace:
					print(f'STEP {steps}: JUMP_IF_NEGATIVE not taken (value={value}) -> PROGRAM INDEX: {program_index}', file=stderr)
			elif token.value == Command.RETURN:
				if not stack:
					raise RuntimeError(f'Stack underflow: cannot return from empty stack at {repr(token)}')
				return_address = stack.pop(0) # type: ignore
				if return_address < 0 or return_address >= len(program):
					raise RuntimeError(f'Invalid return address {return_address} for RETURN command at {repr(token)}')
				program_index = return_address - 1
				if trace:
					print(f'STEP {steps}: RETURN to address {return_address} -> PROGRAM INDEX: {program_index}', file=stderr)
			elif token.value == Command.END:
				if trace:
					print(f'STEP {steps}: END -> PROGRAM TERMINATED', file=stderr)
				break
			elif token.value == Command.OUTPUT_CHAR:
				if not stack:
					raise RuntimeError(f'Stack underflow: cannot output char from empty stack at {repr(token)}')
				if InterpreterAssumptions.OUTPUT_CHAR_POPS_VALUE_FROM_STACK:
					value = stack.pop(0) # type: ignore
				else:
					value = stack[0]
				stdout.write(chr(value))
				stdout.flush()
				if trace:
					print(f'STEP {steps}: OUTPUT_CHAR {repr(chr(value))} -> STACK: {repr(stack)}', file=stderr)
			elif token.value == Command.OUTPUT_NUMBER:
				if not stack:
					raise RuntimeError(f'Stack underflow: cannot output number from empty stack at {repr(token)}')
				if InterpreterAssumptions.OUTPUT_NUMBER_POPS_VALUE_FROM_STACK:
					value = stack.pop(0) # type: ignore
				else:
					value = stack[0]
				stdout.writelines([str(value)])
				stdout.flush()
				if trace:
					print(f'STEP {steps}: OUTPUT_NUMBER {value} -> STACK: {repr(stack)}', file=stderr)
				stdout.flush()
			elif token.value == Command.READ_CHAR:
				program_index += 1

				if not stack:
					raise RuntimeError(f'Stack underflow: cannot heap address from empty stack at {repr(token)}')
				if InterpreterAssumptions.READ_CHAR_POPS_ADDRESS_FROM_STACK:
					address = stack.pop(0) # type: ignore
				else:
					address = stack[0]
				if address < 0 or address >= max_heap_size:
					raise RuntimeError(f'Invalid heap address {address} for READ_CHAR command at {repr(token)}')
				char = stdin.read(1)
				if not char:
					raise RuntimeError(f'End of input reached while reading char at {repr(token)}')
				if address >= len(heap):
					heap.extend([0] * (address - len(heap) + 1))
				heap[address] = ord(char)
				if trace:
					print(f'STEP {steps}: READ_CHAR {repr(char)} -> HEAP[{address}] = {ord(char)}', file=stderr)
			elif token.value == Command.READ_NUMBER:
				program_index += 1
				if not stack:
					raise RuntimeError(f'Stack underflow: cannot heap address from empty stack at {repr(token)}')
				if InterpreterAssumptions.READ_NUMBER_POPS_ADDRESS_FROM_STACK:
					address = stack.pop(0) # type: ignore
				else:
					address = stack[0]
				if address < 0 or address >= max_heap_size:
					raise RuntimeError(f'Invalid heap address {address} for READ_NUMBER command at {repr(token)}')
				number_str = ''
				while True:
					char = stdin.read(1)
					if not char:
						break
					if char in (' ', '\n', '\t'):
						break
					number_str += char
				if not number_str:
					# deal with EOF
					number = -1
				else:
					try:
						number = int(number_str)
					except ValueError:
						raise RuntimeError(f'Invalid number input "{number_str}" at {repr(token)}')
				if address >= len(heap):
					heap.extend([0] * (address - len(heap) + 1))
				heap[address] = number
				if trace:
					print(f'STEP {steps}: READ_NUMBER {number} -> HEAP[{address}] = {number}', file=stderr)
		if trace and token.type == TokenType.COMMENT:
			print(f'STEP {steps}: COMMENT {repr(token.value)}', file=stderr)
		program_index += 1
		steps += 1
	else:
		raise RuntimeError(f'Maximum steps exceeded: {max_steps}')


def main(program_text: str, mode: str, stdin: io.TextIOWrapper=sys.stdin, stdout: io.TextIOWrapper=sys.stdout, stderr: io.TextIOWrapper=sys.stderr):
	program = parse(program_text)

	if mode == 'print_tokens':
		for token in program:
			print(token)
	elif mode == 'print_graph':
		# Implementation for printing graph
		pass
	elif mode == 'execute':
		execute(program, stdin=stdin, stdout=stdout, stderr=stderr)
	elif mode == 'execute_trace':
		execute(program, stdin=stdin, stdout=stdout, stderr=stderr, trace=True)
	else:
		raise ValueError(f'Unknown mode: {mode}')


if __name__ == '__main__':
	if len(sys.argv) < 2:
		print('Usage: python interpreter.py <program_file> [--trace, --print-tokens, --print-graph]')
		sys.exit(1)
	program_file = sys.argv[1]
	with open(program_file, 'r') as f:
		program = f.read()
	mode = 'execute'
	if len(sys.argv) > 2:
		if sys.argv[2] == '--trace':
			mode = 'execute_trace'
		elif sys.argv[2] == '--print-tokens':
			mode = 'print_tokens'
		elif sys.argv[2] == '--print-graph':
			mode = 'print_graph'
	main(program, mode, stdin=sys.stdin, stdout=sys.stdout, stderr=sys.stderr)
