from lark import Lark, Transformer, Token
from lark.exceptions import LarkError
from lark.exceptions import UnexpectedCharacters, UnexpectedToken
import re
import operator
import re
import random as random_module
import sys
from lark import v_args

TOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"|%[^%\n]*%|\b[A-Za-z_]\w*\b')
DEFINE = re.compile(r'\s*define\s+([A-Za-z_]\w*)\s+(.+)')

def preprocess(source):
    defines = {}

    def expand(text):
        return TOKEN.sub(lambda m: defines.get(m.group(), m.group()), text)

    output = []
    for number, line in enumerate(source.split("\n"), start=1):
        match = DEFINE.fullmatch(line.rstrip())
        if match:
            word, definition = match.groups()
            defines[word] = expand(definition)
            output.append("")
        elif line.lstrip().startswith("define "):
            raise SyntaxError(f"Line {number}: use define <word> <definition>")
        else:
            output.append(expand(line))

    return "\n".join(output)

LOOP = re.compile(
    r'^([ \t]*)loop[ \t]+(\d+)[ \t]+([A-Za-z_]\w*)[ \t]*\{\s*\n(.*?)^\1\}[ \t]*$',
    re.MULTILINE | re.DOTALL
)

def unroll(source):
    def repeat(match):
        _, count, name, body = match.groups()

        word = re.compile(
            rf'("[^"\n]*"|%[^%\n]*%)|\b{re.escape(name)}\b'
        )

        return "".join(
            unroll(
                word.sub(
                    lambda w: w.group(1) if w.group(1) is not None else str(i),
                    body
                )
            )
            for i in range(int(count))
        )

    return LOOP.sub(repeat, source)

# ------------------------
# Errors
# ------------------------

class Errors(Exception):
    def __init__(self, message):
        super().__init__(message)
        print(f"[ERROR] {message}")

grammar = r"""
    start: container+

    container: "goto" CONTAINER MESSAGE statement*

    // actions

    ?statement: "var" VARNAME OPERATOR expression BOOLEAN?       -> operate
         | "var" VARNAME "unset" BOOLEAN? -> unset

         | "globalvar" VARNAME OPERATOR expression BOOLEAN? -> globaloperate
         | "globalvar" VARNAME "unset" BOOLEAN? -> globalunset

         | "teamvar" VARNAME MESSAGE OPERATOR expression BOOLEAN? -> teamoperate
         | "teamvar" VARNAME MESSAGE "unset" BOOLEAN?-> teamunset

         | ifaction

         |"title" MESSAGE MESSAGE NUMBER NUMBER NUMBER -> title
         |"actionbar" MESSAGE                         -> actionbar
         |"sound" MESSAGE NUMBER NUMBER MESSAGE -> sound
         |"houseSpawn" -> housespawn
         |"lobby" MESSAGE -> lobby
         |"gamemode" MESSAGE -> gamemode
         |"dropItem" MESSAGE MESSAGE STRING BOOLEAN BOOLEAN BOOLEAN BOOLEAN NUMBER NUMBER -> dropitem
         |"playerWeather" MESSAGE -> weather
         |"displayMenu" MESSAGE -> displaymenu
         |"closeMenu" -> closemenu
         |"parkCheck" -> checkpoint
         |"failParkour" MESSAGE -> failparkour
         |"compassTarget" STRING -> compasstarget
         |"applyLayout" MESSAGE -> applylayout
         |"balanceTeam" -> balanceteam
         |"enchant" MESSAGE NUMBER -> enchant
         |"cancelEvent" -> cancelevent
         |"changeVelocity" NUMBER NUMBER NUMBER -> velocity
         |"launchTarget" MESSAGE STRING NUMBER -> target
         |"function" MESSAGE BOOLEAN -> triggerfunction
         |"exit" -> exitcontainer
         |"setTeam" MESSAGE -> setteam
         |"xpLevel" NUMBER -> xplevel
         |STATSET OPERATOR expression -> operatestat
         |"kill" -> kill
         |"fullHeal" -> fullheal
         |"giveItem" MESSAGE -> giveitem
         |"removeItem" MESSAGE -> removeitem
         |"consumeItem" MESSAGE -> consumeitem
         |"resetInventory" -> resetinventory
         |"applyPotion" MESSAGE NUMBER -> applypotion
         |"clearEffects" -> cleareffects
         |"pause" NUMBER -> pause
         |"displayNametag" BOOLEAN -> displaynametag
         |"changePlayerGroup" MESSAGE -> changegroup
         |"tp" "\"custom_coordinates\"" COORDINATES BOOLEAN -> teleport
         |"tp" "\"house spawn\"" BOOLEAN -> teleportspawn
         |"chat" (MESSAGE | expression) -> chat
         |"random" codeblock -> randomaction

    // Conditions

    ifaction: "if" CTYPE? conditions codeblock else_block?

    conditions: "(" condition ("," condition)* ")"
    code: statement*
    codeblock: "{" code "}"

        condition: "var" VARNAME COMPARISON value           -> variablecondition
             | "placeholder" PLACEHOLDER COMPARISON value   -> placeholdercondition
             | BOOLEANS                                     -> booleancondition
             | STAT COMPARISON value                        -> statcondition
             | STATUS COMPARISON value                      -> statuscondition
             | STATUS MESSAGE                               -> statusshort
             | ARRAY MESSAGE                                -> arraycondition


    STATUS: "hasTeam" | "inRegion" | "damageCause" | "blockType" | "isItem" | "fishingEnv" | "hasGroup"
    STATSET: "changeHealth" | "hungerLevel"

    else_block: "else" codeblock

    // Condition Types:

    STAT: "health" | "hunger" | "damageAmount" | "maxHealth"
    BOOLEANS: "doingParkour" | "isSneaking" | "isFlying" | "canPvp" | "portal"
    ARRAY: "hasItem" | "hasPotion" | "hasPermission"

    value: NUMBER  -> number_value
         | MESSAGE -> string_value


    COMPARISON: "==" | "!=" | "<" | ">" | "<=" | ">="
    PLACEHOLDER: /%[^%\s]+%/
    CTYPE: "and" | "or"



    ?expression: shift

    shift: shift "shl" sum -> lshift
      | shift "shr" sum -> rshift
      | sum

    ?sum: sum "+" term -> add
        | sum "-" term -> sub
        | term

    ?term: term "*" factor -> mul
        | term "/" factor -> div
        | factor

     ?factor: NUMBER -> number
        | "{" expression "}"

    // Input Types

    BOOLEAN: "true" | "false"
    STRING: /"[^"\n]*"/
    MESSAGE: /"[^"\n]*"/
    DIGIT: "0".."9"
    NUMBER: "-"? DIGIT+ ("." DIGIT+)?

    CONTAINER: "function" | "region" | "NPC" | "command" | "event"
    VARNAME: /[a-zA-Z_]\w*/
    OPERATOR: "<<=" | ">>=" | "//=" | "+=" | "-=" | "*=" | "/="| "&=" | "|=" | "^="| "set" | "=" | "inc" | "dec" | "mult" | "div"

    // Future Teleport Command Input Types Formatting

    COORD_NUM: "-"? DIGIT+ ("." DIGIT+)?
    RELATIVE: "~" COORD_NUM?
    NORMAL: RELATIVE | COORD_NUM
    LOCAL: "^" COORD_NUM?

    COORDINATES: "\"" NORMAL (" "+ NORMAL)~2 "\""
         | "\"" LOCAL (" "+ LOCAL)~2 "\""


    // The white space (So it ignors blank lines)

    WHITESPACE: " " | "\t" | "\n"
    %ignore WHITESPACE
    %ignore /\/\/[^\n]*/
"""
# ----------------------------
# Variable Library
# ----------------------------
variables = {}
team_variables = {}
global_variables = {}
containers = {}
depth = 0
MAX_DEPTH = 65

game = {
    "playerX": 0.0,
    "xpLevel": 0.0,
    "playerY": 0.0,
    "playerZ": 0.0,
    "health": 20.0,
    "maxHealth": 20.0,
    "hunger": 20.0,
    "damageAmount": 0.0,
}
boolean_game_state = {
    "doingParkour": False,
    "isSneaking": False,
    "isFlying": False,
    "canPvp": False,
    "portal": False,
    "displayNametag": False,
}
# String Fame States (status)
status = {
    "hasTeam": "",
    "inRegion": "",
    "damageCause": "",
    "blockType": "",
    "isItem": "",
    "fishingEnv": "",
    "hasGroup": "",
}
# Array Game States
arrays = {
    "hasItem": set(),
    "hasPotion": set(),
    "hasPermission": set(),
    "hasGroup": set(),
}

# ----------------------------
# Run the code / Give errors
# ----------------------------
def run(code):
    try:
        parser.parse(code)
    except UnexpectedCharacters as error:
        raise Errors(
            f"[ERROR] Invalid character on line {error.line}"
            f"[ERROR] Math operations can not container variables. Math operations in {{}} only support numbers and definitions."
        )
    except UnexpectedToken as error:
        if error.token.type == "VARNAME":
            raise Errors(f"[ERROR] Variables are not supported inside of math operations (line: {error.line})"
                         f"[ERROR] Math inside {{}} only supports numbers.")
        raise Errors(f"[ERROR] Unexpected token. (line: {error.line})")

COMPARE = {
    "==": operator.eq, "!=": operator.ne,
    "<": operator.lt,  ">": operator.gt,
    "<=": operator.le, ">=": operator.ge,
}

def resolve_placeholder(text):
    inner = text.strip("%")

    if inner.startswith("var.player/"):
        return variables.get(inner[len("var.player/"):], 0)

    if inner.startswith("var.global/"):
        return global_variables.get(inner[len("var.global/"):], 0)

    if inner.startswith("var.team/"):
        parts = inner[len("var.team/"):].split("/", 1)

        if len(parts) != 2:
            raise Errors(f"Invalid team placeholder: {text}")

        team, name = parts
        return team_variables.get(team, {}).get(name, 0)

    raise Errors(f"Unknown Placeholder {text}")

def check(fcondition):
    condtyp = fcondition[0]

    # Boolean Values
    if condtyp == "boolean":
        return boolean_game_state[fcondition[1]]
    # Variable Placeholder Shortcut
    if fcondition[0] == "var":
        _, name, operation, value = fcondition
        return COMPARE[operation](variables.get(name, 0), value)
    # Number Values
    if condtyp == "stat":
        _, name, operation, value = fcondition
        return COMPARE[operation](game[name], value)
    # String Values
    if condtyp == "status":
        _, name, operation, value = fcondition
        return COMPARE[operation](status[name], value)
    # Array Values
    if condtyp == "array":
        _, name, value = fcondition
        return value in arrays[name]
    # Placeholder Values
    if fcondition[0] == "placeholder":
        _, text, operation, value = fcondition
        return COMPARE[operation](resolve_placeholder(text), value)



def check_types(left, right, line):
    if type(left) is not type(right):
        where = f" (line: {line})" if line else ""
        raise Errors(f"[LOGGER ERROR] Mismatched Types (line: {line})")

# ----------------------------
# Read Tokens >> Give Output
# ----------------------------
class Transformer(Transformer):


    def var(self, items): return variables.get(str(items[0]), 0)
    def number(self, items):
        text = str(items[0])
        return float(text) if "." in text else int(text)

    @v_args(meta=True)

    def add(self, meta, items):
        left, right = items
        check_types(left, right, meta.line)
        return left + right

    def sub(self, meta, items):
        left, right = items
        check_types(left, right, meta.line)
        return left - right

    def mul(self, meta, items):
        left, right = items
        check_types(left, right, meta.line)
        return left * right

    def div(self, meta, items):
        left, right = items
        check_types(left, right, meta.line)
        return left / right


    def lshift(self, items):
        left, right = map(int, items)

        if not 0 <= right <= 31:
            raise Errors("[CALCULATOR] Shift amount must be between 0 and 31")

        return float((left << right) & 0xFFFFFFFF)


    def rshift(self, items):
        left, right = map(int, items)

        if not 0 <= right <= 31:
            raise Errors("[CALCULATOR] Shift amount must be between 0 and 31")

        return float((left & 0xFFFFFFFF) >> right)

    def ifaction(self, items):
        items = list(items)

        ctype = "and"
        if items and isinstance(items[0], Token) and items[0].type == "CTYPE":
            ctype = str(items.pop(0))

        conditions = items.pop(0)
        then_block = items.pop(0)
        else_block = items.pop(0) if items else None

        return ("ifaction", [ctype, conditions, then_block, else_block])

    def globaloperate(self, items): return ("globaloperate", [ str(items[0]), str(items[1]), items[2] ])
    def globalunset(self, items): return ("globalunset", [ str(items[0])])
    def teamoperate(self, items): return ("teamoperate", [ str(items[0]), str(items[1])[1:-1], str(items[2]), items[3]])
    def teamunset(self, items):
        name, team = items
        return ("teamunset", [str(name), str(team)[1:-1]])

    def start(self, items):
        return list(items)

    def container(self, items):
        return ("container", (str(items[0]), str(items[1])[1:-1], list(items[2:])))

    # (rule_name, children)
    def __default__(self, data, children, meta):
        return (str(data), children)

    def shift(self, items):
        return items[0]
    # - - - - - - - - -
    # CONDITIONS
    # - - - - - - - - -
    def number_value(self, items):
        text = str(items[0])
        return float(text) if "." in text else int(text)
    def string_value(self, items): return str(items[0])[1:-1]
    def statcondition(self, items): return ("stat", str(items[0]), str(items[1]), items[2])
    def statuscondition(self, items):return ("status", str(items[0]), str(items[1]), items[2])
    def arraycondition(self, items): return ("array", str(items[0]), str(items[1])[1:-1])
    def statusshort(self, items): return ("status", str(items[0]), "==", str(items[1])[1:-1])

    def variablecondition(self, items):
        return ("var", str(items[0]), str(items[1]), items[2])
    def placeholdercondition(self, items):
        return ("placeholder", str(items[0]), str(items[1]), items[2])

    def booleancondition(self, items):
        return ("boolean", str(items[0]))

    def conditions(self, items): return list(items)
    def code(self, items): return list(items)
    def codeblock(self, items):  return items[0]
    def else_block(self, items): return items[0]





parser = Lark(grammar, parser="lalr")
Transformer = Transformer()


class ContainerExit(Exception):
    pass

class Actions():

    def ifaction(self, items):
        ctype, conditions, then_block, else_block = items
        results = [check(c) for c in conditions]
        passed = any(results) if ctype == "or" else all(results)
        block = then_block if passed else else_block

        if block is not None:
            for node in block:
                execute(node)

    def giveitem(self, items):
        item = str(items[0])[1:-1]
        arrays["hasItem"].add(item)
        print("[INVENTORY] added " + item + " to inventory")

    def removeitem(self, items):
        item = str(items[0])[1:-1]
        arrays["hasItem"].discard(item)
        print("[INVENTORY] removed " + item + " from inventory")

    def exitcontainer(self, items):
        raise ContainerExit()
    def operatestat(self, items):
        name = STATSET_TO_GAME.get(str(items[0]), str(items[0]))
        apply_op(game, name, str(items[1]), items[2])
    # Numbers
    def var(self, items): return variables.get(str(items[0]), 0)
    def number(self, items): return float(items[0])


    def triggerfunction(self, items):
        everyone = str(items[1]) == "true"
        call_container("function", str(items[0])[1:-1])

        if everyone:
            print("[FUNCTION] triggered: " + str(items[0]))
            print("^^ [SANDBOX LIMIT] Only simulating one player ran 1 time")

    def operate(self, items):
        apply_op(variables, str(items[0]), str(items[1]), items[2])

    def chat(self, items):
        value = items[0]
        message = f"{value:g}" if isinstance(value, float) else str(value)[1:-1]
        print("[MESSAGE] " + message)


    def title(self, items):
        title = str(items[0])[1:-1]
        subtitle = str(items[1])[1:-1]
        fadein = str(items[2])
        stay = str(items[3])
        fadeout = str(items[4])
        print("[TITLE] title: " + title)
        print("[TITLE] subtitle: " + subtitle)
        print("[TITLE] // fadein: " + fadein + " || stay: " + stay + " || fadeout: " + fadeout)

    def actionbar(self, items):
        text = str(items[0])[1:-1]
        print("[ACTIONBAR] " + text)

    def sound(self, items):
        sound = str(items[0])[1:-1]
        volume = str(items[1])
        pitch = str(items[2])
        location = str(items[3])[1:-1]
        print("[SOUND] played " + sound + " at " + location)
        print("[SOUND] // Pitch: " + pitch + " || Volume: " + volume)

    def housespawn(self, items):
        print("[HOUSESPAWN] Sent to House Spawn! (X:0, Y:0, Z:0)")
        game["playerX"] = 0.0
        game["playerY"] = 0.0
        game["playerZ"] = 0.0

    def lobby(self, items):
        location = str(items[0])[1:-1]
        print("[LOBBY] lobby: " + location)

    def gamemode(self, items):
        gamemode = str(items[0])[1:-1]
        print("[GAMEMODE] set: " + gamemode)

    def dropitem(self, items):
        item = str(items[0])[1:-1]
        location = str(items[1])[1:-1]
        coordinates = str(items[2])[1:-1]

        dropNaturally = str(items[3])
        disableMerging = str(items[4])
        prioritizePlayer = str(items[5])
        fallBacktoInventory = str(items[6])

        despawnDuration = str(items[7])
        pickup = str(items[8])

        print("[DROPITEM]: dropped a " + item + " at " + location + " " + coordinates)
        print("[DROPITEM] // Drop Naturally: " + dropNaturally + "Disable Merging: " + disableMerging + "Prioritize Player: " + prioritizePlayer + "Fall Back to Inventory: " + fallBacktoInventory)
        print("[DROPITEM] // For: " + despawnDuration + " Ticks" + "Delay: " + pickup + " Ticks")
    def cleareffects(self, items):
        arrays["hasPotion"].clear()
        print("[EFFECT] Potion affects cleared")

    def setteam(self, items):
        team = str(items[0])[1:-1]
        status["hasTeam"] = team

    def changegroup(self, items):
        status["hasGroup"] = str(items[0])[1:-1]

    def displayNametag(self, items):
        value = str(items[0])
        boolean_game_state["displayNametag"] = value

    def xplevel(self, items):
        game["xpLevel"] += float(items[0])

    def compasstarget(self, items):
        target = str(items[0])[1:-1]
        print("[COMPASS TARGET] " + target)

    def weather(self, items):
        weather = str(items[0])[1:-1]
        print("[WEATHER] Set weather to: " + weather)

    def maxhealth(self, items):
        game["health"] == game["maxHealth"]

    def playertime(self, items):
        time = str(items[0])[1:-1]
        print("[TIME] set to " + time)

    def displaymenu(self, items):
        menu = str(items[0])[1:-1]
        print("[MENU] opened: " + menu)

    def closemenu(self, items):
        print("[MENU] closed")

    def checkpoint(self, items):
        print("[CHECKPOINT]")

    def checkpoint(self, items):
        print("[CHECKPOINT]")

    def failparkour(self, items):
        reason = str(items[0])[1:-1]
        print("[PARKOUR FAILED] reason:" + reason)

    def randomaction(self, items):
        choices = items[0]

        if not choices:
            return

        selected = random_module.choice(choices)
        execute(selected)

    def applylayout(self, items):
        layoutname = str(items[0])[1:-1]
        print("[APPLYLAYOUT] applied layout: " + layoutname)
        print("^^ [SANDBOX LIMIT] This editor does NOT fully support this action")

    def balanceteam(self, items):
        print("[BALANCE TEAM] Preformed")
        print("^^ [SANDBOX LIMIT] This editor does NOT fully support this action")

    def enchant(self, items):
        print("[ENCHANT] Enchanted Item")
        print("^^ [SANDBOX LIMIT] This editor does NOT fully support this action")

    def cancelevent(self, items):
        print("[CANCELEVENt] Preformed")
        print("^^ [SANDBOX LIMIT] This editor does NOT fully support this action")

    def velocity(self, items):
        print("[CHANGEVELOCITY] Preformed")
        print("^^ [SANDBOX LIMIT] This editor does NOT fully support this action")

    def target(self, items):
        print("[LAUNCHTARGET] Preformed")
        print("^^ [SANDBOX LIMIT] This editor does NOT fully support this action")

    def kill(self, items):
        game["health"] == 0
        print("[KILL] health set to 0")
        print("^^ [SANDBOX LIMIT] Sandbox does not support respawn")

    def consumeitem(self, items):
        item = str(items[0])[1:-1]
        arrays["hasItem"].discard(item)
        print("[INVENTORY] consumed " + item)
        print("^^ [SANDBOX LIMIT] Housing Sandbox is limited as we don't simulate held items")

    def resetinventory(self, items):
        arrays["hasItem"].clear()
        print("[INVENTORY] cleared")
        print("^^ [SANDBOX LIMIT] Housing Sandbox does not support custom default inventories so it removed all items")

    def applypotion(self, items):
        item = str(items[0])[1:-1]
        arrays["hasPotion"].add(item)
        print("[EFFECT] added " + item + " to effects")
        print("^^ [SANDBOX LIMIT] Housing Sandbox does not support potion durations")

    def pause(self, items):
        time = str(items[0])
        print("[PAUSE] paused for " + time + " ticks")
        print("^^ [SANDBOX LIMIT] Housing Sandbox does not simulate time")
    def teleport(self, items):
        parts = str(items[0])[1:-1].split()

        for axis, part in zip(("playerX", "playerY", "playerZ"), parts):
            if part[0] in "~^":
                game[axis] += float(part[1:] or 0)
            else:
                game[axis] = float(part)

        print(f"[TP] X:{game['playerX']:g} Y:{game['playerY']:g} Z:{game['playerZ']:g}")
        if parts[0].startswith("^"):
            print("^^ [SANDBOX LIMIT] Player assumed to be facing north")
    def teleportspawn(self, items):
        self.housespawn([])


    def unset(self, items):
        name = str(items[0])
        variables.pop(name, None)

    def globaloperate(self, items):
        apply_op(global_variables, *items)

    def globalunset(self, items):
        global_variables.pop(str(items[0]), None)

    def teamoperate(self, items):
        name, team, operation, value = items

        store = team_variables.setdefault(team, {})
        apply_op(store, name, operation, value)

    def teamunset(self, items):
        name, team = items

        store = team_variables.get(team)

        if store is not None:
            store.pop(name, None)

            if not store:
                team_variables.pop(team, None)

actions = Actions()

def execute(node):
    name, children = node
    getattr(actions, name)(children)

def apply_op(store, name, operation, value):
    current = store.get(name, 0)

    if operation not in ("set", "="):
        check_types(current, value, None)
    if operation in ("set", "="):
        store[name] = value
    elif operation in ("inc", "+="):
        store[name] = current + value
    elif operation in ("dec", "-="):
        store[name] = current - value
    elif operation in ("mult", "*="):
        store[name] = current * value
    elif operation in ("div", "/="):
        store[name] = current / value
    elif operation == "//=":
        store[name] = current // value
    elif operation == "&=":
        store[name] = float(int(current) & int(value))
    elif operation == "|=":
        store[name] = float(int(current) | int(value))
    elif operation == "^=":
        store[name] = float(int(current) ^ int(value))
    elif operation in ("<<=", ">>="):
        shift = int(value)

        if not 0 <= shift <= 31:
            raise Errors("Shift amount must be between 0 and 31")

        if operation == "<<=":
            store[name] = float((int(current) << shift) & 0xFFFFFFFF)
        else:
            store[name] = float((int(current) & 0xFFFFFFFF) >> shift)

STATSET_TO_GAME = {
    "hungerLevel": "hunger",
    "changeHealth": "health",
    "maxHealth" : "maxHealth",
}
class ContainerExit(Exception):
    pass

def call_container(container, name):
    global depth
    if (container, name) not in containers:
        raise Errors(f'"{name}" is not a member of {container}')
    if depth >= MAX_DEPTH:
        raise Errors(f'[LIMIT] Type: Depth Limit')
    depth += 1
    try:
        for node in containers[(container, name)]:
            try:
                execute(node)
            except ContainerExit:
                break
    finally:
        depth -= 1

def load(code):
    print("[BUILD] New build deployed successfully!")
    try:
        nodes = Transformer.transform(parser.parse(unroll(preprocess(code))))
    except UnexpectedCharacters as error:
        raise Errors(f" [SYNTAX] Invalid character (line: {error.line})")
    except UnexpectedToken as error:
        raise Errors(f" [TOKEN] Unexpected token (line: {error.line})")

    for kind, data in nodes:
        if kind == "container":
            container, cname, body = data
            containers[(container, cname)] = body
        else:
            execute((kind, data))


TRIGGER = re.compile(r'^/trigger(?:\s+(\w+))?\s+"([^"]+)"\s*$')
CONDITION = re.compile(r'^/set\s+(\w+)\s+(.+)$')
ARRAY_CMD = re.compile(r'^/(add|remove)\s+(\w+)\s+(.+)$')

def console():
    print('[TERMINAL] Run: /trigger <container> "name" eg. /trigger function "Hello World"')
    while True:
        line = input("> ").strip()
        if line == "exit":
            raise ContainerExit()

        match = CONDITION.match(line)
        if match:
            name, raw = match.group(1), match.group(2).strip().strip('"')
            if name in boolean_game_state and raw.lower() in ("true", "false"):
                boolean_game_state[name] = raw.lower() == "true"
                print(f"[TERMINAL] {name} set to {raw.lower()}")
            elif name in game:
                try:
                    game[name] = float(raw)
                    print(f"[TERMINAL] {name} set to {game[name]:g}")
                except ValueError:
                    print(f"[TERMINAL] {name} needs a number")
            elif name in status:
                status[name] = raw
                print(f"[TERMINAL] {name} set to \"{raw}\"")
            else:
                print(f"[TERMINAL] Unknown state: {name}")
            continue

        match = ARRAY_CMD.match(line)
        if match:
            action, name, value = match.group(1), match.group(2), match.group(3).strip().strip('"')
            if name not in arrays:
                print(f"[TERMINAL] Unknown array game state: {name}")
            elif action == "add":
                arrays[name].add(value)
                print(f"[TERMINAL] {value} has been added to \"{name}\"")
            else:
                arrays[name].discard(value)
                print(f"TERMINAL] {value} has been removed from \"{name}\"")
            continue

        regex = TRIGGER.match(line)
        if not regex:
            print("[TERMINAL] Unknown command")
            continue
        try:
            call_container(regex.group(1) or "function", regex.group(2))
        except Errors:
            pass
