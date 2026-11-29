"""Source of codeedit/click_cases.json (run: python3 codeedit/click_cases_src.py). Original tasks authored for this
repository: each names a function of pallets/click 8.5.1 and the calls whose golden outputs become its tests.
Families: parsing, types, errors, config, composition, help, cross_file (a parser.py bug seen through commands)."""
import json
from pathlib import Path

CMD_FLAGS = '''
@click.command()
@click.option("-a", is_flag=True)
@click.option("-b", is_flag=True)
@click.option("-c", "cval")
def flags(a, b, cval):
    click.echo(f"a={a} b={b} c={cval}")
'''
CMD_NARGS = '''
@click.command()
@click.option("--pt", nargs=2, type=int)
@click.option("--name")
@click.option("--tag", multiple=True)
def nargs(pt, name, tag):
    click.echo(f"pt={pt} name={name} tag={tag}")
'''
CMD_ARGS = '''
@click.command()
@click.argument("src", nargs=-1)
@click.argument("dst", nargs=1)
def copy(src, dst):
    click.echo(f"src={src} dst={dst}")
@click.command()
@click.argument("pair", nargs=2)
@click.argument("rest", nargs=-1)
def pairs(pair, rest):
    click.echo(f"pair={pair} rest={rest}")
'''
CMD_COUNT = '''
@click.command()
@click.option("-v", "--verbose", count=True)
@click.option("--x", multiple=True, type=int)
@click.option("--mode", flag_value="fast")
def counting(verbose, x, mode):
    click.echo(f"v={verbose} x={x} mode={mode}")
'''
CMD_INTER = '''
@click.command(context_settings={"allow_interspersed_args": True})
@click.option("--flag", is_flag=True)
@click.argument("items", nargs=-1)
def inter(flag, items):
    click.echo(f"flag={flag} items={items}")
@click.command(context_settings={"allow_interspersed_args": False})
@click.option("--flag", is_flag=True)
@click.argument("items", nargs=-1)
def strict(flag, items):
    click.echo(f"flag={flag} items={items}")
'''
CMD_REQ = '''
@click.command()
@click.option("--level", type=click.Choice(["low", "high"]), required=True)
def need_opt(level):
    click.echo(level)
@click.command()
@click.argument("path")
def need_arg(path):
    click.echo(path)
@click.command()
@click.option("--item", multiple=True, required=True)
@click.option("--size", nargs=2, type=int, required=True)
def need_multi(item, size):
    click.echo(f"{item} {size}")
@click.command()
@click.argument("files", nargs=-1, required=True)
def need_files(files):
    click.echo(f"{files}")
'''
CMD_ENV = '''
@click.command()
@click.option("--n", envvar="APP_N", type=int, default=1, show_default=True)
@click.option("--word", envvar="APP_WORD", multiple=True)
@click.option("--pair", envvar="APP_PAIR", nargs=2, type=int)
def env_cmd(n, word, pair):
    click.echo(f"n={n} word={word} pair={pair}")
@click.command(context_settings={"auto_envvar_prefix": "TOOL"})
@click.option("--depth", type=int, default=3)
def auto_env(depth):
    click.echo(f"depth={depth}")
@click.command(context_settings={"default_map": {"n": 7}})
@click.option("--n", envvar="APP_N", type=int, default=1)
def mapped(n):
    click.echo(f"n={n}")
'''
GRP = '''
@click.group(context_settings={"token_normalize_func": str.lower})
def grp():
    pass
@grp.command()
def sub():
    click.echo("sub ran")
@grp.command(name="build-all")
@click.option("--jobs", type=int, default=1)
def build_all(jobs):
    click.echo(f"build jobs={jobs}")
@click.group(chain=True)
def pipe():
    pass
@pipe.command()
def one():
    click.echo("one")
@pipe.command()
def two():
    click.echo("two")
'''
CMD_TYPES = '''
@click.command()
@click.option("--p", nargs=2, type=int)
@click.option("--m", multiple=True, type=int)
@click.option("--mp", multiple=True, nargs=2, type=(str, int))
@click.option("--d", nargs=2, type=float, default=(1.5, 2.5))
def typed(p, m, mp, d):
    click.echo(f"p={p} m={m} mp={mp} d={d}")
'''

T = []


def task(id, family, file, qualname, calls, setup=""):
    T.append({"id": id, "family": family, "file": file, "qualname": qualname, "setup": setup, "calls": calls})


task("click-unpack-args", "parsing", "parser.py", "_unpack_args", [
    'click.parser._unpack_args(["a", "b", "c", "d"], [1, -1, 1])',
    'click.parser._unpack_args(["a", "b", "c"], [2, 1])',
    'click.parser._unpack_args(["a", "b", "c", "d", "e"], [-1, 2])',
    'click.parser._unpack_args(["a"], [1, 1])',
    'click.parser._unpack_args([], [-1])',
    'click.parser._unpack_args(["x", "y", "z"], [1])',
    'click.parser._unpack_args(["p", "q", "r", "s"], [2, -1])',
], setup="import click.parser\n")
task("click-split-opt", "parsing", "parser.py", "_split_opt", [
    'click.parser._split_opt("--foo")', 'click.parser._split_opt("-f")', 'click.parser._split_opt("foo")',
    'click.parser._split_opt("++x")', 'click.parser._split_opt("/w")', 'click.parser._split_opt("-")',
    'click.parser._split_opt("--")',
], setup="import click.parser\n")
task("click-short-opt-cluster", "cross_file", "parser.py", "_OptionParser._match_short_opt", [
    'run(flags, "-ab")', 'run(flags, "-abc", "v")', 'run(flags, "-cv")', 'run(flags, "-ba", "-c", "w")',
    'run(flags, "-ax")', 'run(flags, "-c")', 'run(flags, "-abcxyz")',
], setup=CMD_FLAGS)
task("click-option-values-nargs", "cross_file", "parser.py", "_OptionParser._get_value_from_state", [
    'run(nargs, "--pt", "1", "2")', 'run(nargs, "--pt", "1")', 'run(nargs, "--name=val")',
    'run(nargs, "--name")', 'run(nargs, "--tag", "a", "--tag", "b")', 'run(nargs, "--pt", "3", "4", "--name", "n")',
    'run(nargs, "--name", "--tag")',
], setup=CMD_NARGS)
task("click-argument-process", "cross_file", "parser.py", "_Argument.process", [
    'run(copy, "a", "b", "c")', 'run(copy, "only")', 'run(copy)', 'run(pairs, "x", "y")',
    'run(pairs, "x", "y", "z", "w")', 'run(pairs, "x")',
], setup=CMD_ARGS)
task("click-option-process", "cross_file", "parser.py", "_Option.process", [
    'run(counting, "-vvv")', 'run(counting, "-v", "--verbose")', 'run(counting, "--x", "1", "--x", "2")',
    'run(counting, "--mode")', 'run(counting)', 'run(counting, "-vv", "--x", "5", "--mode")',
], setup=CMD_COUNT)
task("click-interspersed", "parsing", "parser.py", "_OptionParser._process_args_for_options", [
    'run(inter, "a", "--flag", "b")', 'run(inter, "--", "--flag")', 'run(strict, "a", "--flag")',
    'run(strict, "--flag", "a", "b")', 'run(inter, "--flag", "--", "-x")', 'run(strict, "--", "a")',
], setup=CMD_INTER)
task("click-option-decls", "parsing", "core.py", "Option._parse_decls", [
    'vars_of(click.Option(["-f", "--foo-bar"]))', 'vars_of(click.Option(["--shout/--no-shout"]))',
    'vars_of(click.Option(["--x", "dest"]))', 'vars_of(click.Option(["-v"]))',
    'vars_of(click.Option(["--debug/-D"]))', 'vars_of(click.Option(["--a", "-b", "--long-name"]))',
    'click.Option(["dest", "other"])', 'click.Option(["--on/--off", "-o"]).secondary_opts',
], setup="def vars_of(o):\n    return (o.name, o.opts, o.secondary_opts)\n")
task("click-argument-decls", "parsing", "core.py", "Argument._parse_decls", [
    'click.Argument(["filename"]).name', 'click.Argument(["file-name"]).name', 'click.Argument(["Src"]).name',
    'click.Argument(["a", "b"])', 'click.Argument([])', 'click.Argument(["x"], nargs=2).nargs',
])
task("click-type-cast", "types", "core.py", "Parameter.type_cast_value", [
    'run(typed, "--p", "1", "2")', 'run(typed, "--p", "1", "x")', 'run(typed, "--m", "1", "--m", "2")',
    'run(typed, "--m", "1", "--m", "x")', 'run(typed, "--mp", "a", "1", "--mp", "b", "2")', 'run(typed)',
    'run(typed, "--d", "0.5", "1")',
], setup=CMD_TYPES)
task("click-missing-parameter", "errors", "exceptions.py", "MissingParameter.format_message", [
    'run(need_opt)', 'run(need_arg)', 'run(need_multi, "--size", "1", "2")', 'run(need_files)',
    'click.MissingParameter(param_type="parameter").format_message()',
    'click.MissingParameter(message="custom", param_hint="--x").format_message()',
], setup=CMD_REQ)
task("click-value-is-missing", "errors", "core.py", "Parameter.value_is_missing", [
    'run(need_multi, "--size", "1", "2")', 'run(need_multi, "--item", "a")',
    'run(need_multi, "--item", "a", "--size", "1", "2")', 'run(need_files)', 'run(need_files, "f1", "f2")',
    'run(need_opt, "--level", "low")',
], setup=CMD_REQ)
task("click-envvar", "config", "core.py", "Option.value_from_envvar", [
    'run(env_cmd)', 'run(env_cmd, env={"APP_N": "3"})', 'run(env_cmd, env={"APP_WORD": "a b  c"})',
    'run(env_cmd, env={"APP_PAIR": "4 5"})', 'run(env_cmd, env={"APP_PAIR": "4"})', 'run(auto_env, env={"TOOL_DEPTH": "9"})',
    'run(env_cmd, "--n", "2", env={"APP_N": "3"})',
], setup=CMD_ENV)
task("click-consume-value", "config", "core.py", "Option.consume_value", [
    'run(mapped)', 'run(mapped, env={"APP_N": "4"})', 'run(mapped, "--n", "2", env={"APP_N": "4"})',
    'run(env_cmd)', 'run(auto_env)', 'run(auto_env, "--depth", "1", env={"TOOL_DEPTH": "9"})',
], setup=CMD_ENV)
task("click-resolve-command", "composition", "core.py", "Group.resolve_command", [
    'run(grp, "sub")', 'run(grp, "SUB")', 'run(grp, "nosuch")', 'run(grp, "build-all", "--jobs", "4")',
    'run(grp, "Build-All")', 'run(pipe, "one", "two")', 'run(pipe, "two", "three")',
], setup=GRP)
task("click-get-params", "composition", "core.py", "Command.get_params", [
    'names(click.Command("c", params=[click.Option(["--x"])]))',
    'names(click.Command("c", params=[click.Option(["--x"])], add_help_option=False))',
    'names(click.Command("c", params=[click.Argument(["a"]), click.Option(["--x"])], context_settings={"help_option_names": ["-h", "--help"]}))',
    'run(grp, "build-all", "--help")', 'run(grp, "--help")',
], setup=GRP + '''
def names(cmd):
    return [(p.name, p.opts) for p in cmd.get_params(click.Context(cmd))]
''')
task("click-format-commands", "composition", "core.py", "Group.format_commands", [
    'run(grp, "--help")', 'run(pipe, "--help")', 'run(big, "--help")', 'run(hidden, "--help")',
    'run(big, "--help", env={"COLUMNS": "40"})',
], setup=GRP + '''
@click.group()
def big():
    """A group with several commands."""
@big.command(help="Create a new project from the given template, copying files and resolving variables.")
def create():
    pass
@big.command(short_help="Remove it.")
def remove():
    pass
@big.command(name="list-all", help="List.")
def list_all():
    pass
@click.group()
def hidden():
    pass
@hidden.command(hidden=True)
def secret():
    pass
@hidden.command(help="Visible one.")
def shown():
    pass
@click.group()
def empty():
    pass
''')
task("click-write-dl", "help", "formatting.py", "HelpFormatter.write_dl", [
    'dl(40, [("a", "short"), ("longer-term", "a long help text that wraps around the column")])',
    'dl(60, [("-f, --force", "Overwrite."), ("--very-long-option-name-here", "Description that follows")])',
    'dl(30, [("x", ""), ("yy", "two words")])', 'dl(50, [("a", "one"), ("b", "two")], col_max=4)',
    'dl(50, [("a", "one"), ("bbb", "two")], col_spacing=5)', 'dl(50, [("one", "two", "three")])',
], setup='''
def dl(width, rows, **kw):
    f = click.HelpFormatter(width=width)
    f.write_dl(rows, **kw)
    return f.getvalue()
''')
task("click-short-help", "help", "utils.py", "_make_default_short_help", [
    'short("This is a long sentence. And another.", 20)', 'short("Short.", 45)',
    'short("First sentence. Second sentence that is long.", 45)', 'short("word " * 20, 30)',
    'short("\\x08Keep this exactly as is.", 10)', 'short("a.b.c d", 3)', 'short("", 10)',
    'short("Multi\\nline\\n\\nparagraph two", 45)',
], setup="import click.utils\ndef short(h, n):\n    return click.utils._make_default_short_help(h, n)\n")
task("click-write-usage", "help", "formatting.py", "HelpFormatter.write_usage", [
    'usage(80, "prog", "[OPTIONS] FILE")', 'usage(30, "a-very-long-program-name", "[OPTIONS] SRC... DST")',
    'usage(40, "prog", "")', 'usage(80, "prog", "ARGS", prefix="Run: ")',
    'usage(20, "p", "[OPTIONS] ONE TWO THREE FOUR FIVE SIX")',
], setup='''
def usage(width, prog, args, **kw):
    f = click.HelpFormatter(width=width)
    f.write_usage(prog, args, **kw)
    return f.getvalue()
''')
task("click-join-options", "help", "formatting.py", "join_options", [
    'click.formatting.join_options(["--foo", "-f"])', 'click.formatting.join_options(["/debug"])',
    'click.formatting.join_options(["--a", "--b", "-c"])', 'click.formatting.join_options(["-x"])',
    'click.formatting.join_options([])', 'click.formatting.join_options(["--long", "/s", "-q"])',
], setup="import click.formatting\n")
task("click-interpret-color", "help", "termui.py", "_interpret_color", [
    'click.style("x", fg="red")', 'click.style("x", fg="bright_blue")', 'click.style("x", bg="green")',
    'click.style("x", fg=196)', 'click.style("x", fg=(255, 0, 10))', 'click.style("x", bg=(1, 2, 3))',
    'click.style("x", fg="nosuch")', 'click.style("x", bg=17, fg="reset")',
])

out = Path(__file__).with_name("click_cases.json")
out.write_text(json.dumps({"source": "pallets/click 8.5.1", "tasks": T}, indent=1) + "\n")
print(f"{len(T)} tasks -> {out.name}")
