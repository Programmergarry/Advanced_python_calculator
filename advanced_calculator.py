import ast
import math
import operator
import re
import tkinter as tk


class SafeMathEvaluator:
    """Safely evaluates mathematical expressions using an AST whitelist."""

    BINARY_OPS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }

    UNARY_OPS = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def __init__(self, angle_mode="DEG"):
        self.angle_mode = angle_mode

    def _to_radians(self, x):
        return math.radians(x) if self.angle_mode == "DEG" else x

    def _from_radians(self, x):
        return math.degrees(x) if self.angle_mode == "DEG" else x

    def _functions(self):
        return {
            "sin": lambda x: math.sin(self._to_radians(x)),
            "cos": lambda x: math.cos(self._to_radians(x)),
            "tan": lambda x: math.tan(self._to_radians(x)),
            "asin": lambda x: self._from_radians(math.asin(x)),
            "acos": lambda x: self._from_radians(math.acos(x)),
            "atan": lambda x: self._from_radians(math.atan(x)),
            "sqrt": math.sqrt,
            "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x),
            "log": math.log10,
            "ln": math.log,
            "exp": math.exp,
            "abs": abs,
            "round": round,
            "fact": lambda x: math.factorial(int(x)),
        }

    def _constants(self):
        return {
            "pi": math.pi,
            "e": math.e,
        }

    def _auto_close_parens(self, text: str) -> str:
        open_count = text.count("(") - text.count(")")
        if open_count > 0:
            return text + (")" * open_count)
        return text

    def _insert_implicit_multiplication(self, text: str) -> str:
        text = re.sub(
            r"(\d|\)|π|e)(?=(?:sin|cos|tan|asin|acos|atan|sqrt|cbrt|log|ln|exp|abs|round|fact)\()",
            r"\1*",
            text,
        )
        text = re.sub(r"(\d|\)|π|e)\(", r"\1*(", text)
        text = re.sub(r"(\d|\))\s*(π|e)\b", r"\1*\2", text)
        return text

    def evaluate(self, expr: str) -> float | int:
        normalized = (
            expr.replace("×", "*")
            .replace("÷", "/")
            .replace("^", "**")
            .replace("π", "pi")
        )
        normalized = self._insert_implicit_multiplication(normalized)
        normalized = self._auto_close_parens(normalized)
        normalized = self._replace_factorials(normalized)

        tree = ast.parse(normalized, mode="eval")
        return self._eval_node(tree.body)

    def _replace_factorials(self, text: str) -> str:
        """Converts trailing `!` (e.g. `5!` or `(2+3)!`) into `fact(...)`."""
        while "!" in text:
            idx = text.find("!")
            left = text[:idx].rstrip()
            if not left:
                raise ValueError("Invalid factorial syntax")

            if left.endswith(")"):
                depth = 0
                start = None
                for i in range(len(left) - 1, -1, -1):
                    if left[i] == ")":
                        depth += 1
                    elif left[i] == "(":
                        depth -= 1
                        if depth == 0:
                            start = i
                            break
                if start is None:
                    raise ValueError("Mismatched parentheses before '!'")
                operand = left[start:]
                prefix = left[:start]
            else:
                i = len(left) - 1
                while i >= 0 and (left[i].isalnum() or left[i] == "."):
                    i -= 1
                operand = left[i + 1 :]
                prefix = left[: i + 1]
                if not operand:
                    raise ValueError("Invalid operand before '!'")

            text = f"{prefix}fact({operand}){text[idx + 1:]}"
        return text

    def _eval_node(self, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value

        if isinstance(node, ast.Name):
            constants = self._constants()
            if node.id in constants:
                return constants[node.id]
            raise ValueError(f"Unknown identifier: {node.id}")

        if isinstance(node, ast.UnaryOp):
            op_func = self.UNARY_OPS.get(type(node.op))
            if not op_func:
                raise ValueError("Unsupported unary operator")
            return op_func(self._eval_node(node.operand))

        if isinstance(node, ast.BinOp):
            op_func = self.BINARY_OPS.get(type(node.op))
            if not op_func:
                raise ValueError("Unsupported binary operator")
            return op_func(self._eval_node(node.left), self._eval_node(node.right))

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise ValueError("Only direct function calls are allowed")
            func = self._functions().get(node.func.id)
            if not func:
                raise ValueError(f"Unknown function: {node.func.id}")
            if len(node.args) != 1 or node.keywords:
                raise ValueError("Functions accept exactly one argument")
            return func(self._eval_node(node.args[0]))

        raise ValueError("Unsupported expression")


class AdvancedCalculatorGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Scientific Calculator")
        self.root.geometry("460x680")
        self.root.minsize(400, 580)
        self.root.configure(bg="#121417")

        self.evaluator = SafeMathEvaluator(angle_mode="DEG")
        self.expression_var = tk.StringVar(value="")
        self.result_var = tk.StringVar(value="0")
        self.mode_var = tk.StringVar(value="DEG")
        self.history: list[str] = []

        self._build_ui()
        self._bind_keys()

    def _build_ui(self):
        top_bar = tk.Frame(self.root, bg="#121417", padx=12, pady=8)
        top_bar.pack(fill=tk.X)

        self.mode_btn = tk.Button(
            top_bar,
            textvariable=self.mode_var,
            command=self.toggle_angle_mode,
            bg="#1f242d",
            fg="#7cc4fa",
            activebackground="#2c3340",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10, "bold"),
            padx=12,
            pady=4,
            cursor="hand2",
        )
        self.mode_btn.pack(side=tk.LEFT)

        tk.Button(
            top_bar,
            text="History",
            command=self.toggle_history_panel,
            bg="#1f242d",
            fg="#c9d1d9",
            activebackground="#2c3340",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10),
            padx=12,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.RIGHT)

        display_frame = tk.Frame(self.root, bg="#181b20", padx=14, pady=12)
        display_frame.pack(fill=tk.X, padx=12, pady=(0, 8))

        # Use a Label so keyboard events always go through our unified key handler
        self.expr_label = tk.Label(
            display_frame,
            textvariable=self.expression_var,
            bg="#181b20",
            fg="#9ba3b0",
            font=("Consolas", 14),
            anchor="e",
        )
        self.expr_label.pack(fill=tk.X)

        self.result_label = tk.Label(
            display_frame,
            textvariable=self.result_var,
            bg="#181b20",
            fg="#ffffff",
            font=("Segoe UI", 28, "bold"),
            anchor="e",
        )
        self.result_label.pack(fill=tk.X, pady=(4, 0))

        self.history_frame = tk.Frame(self.root, bg="#181b20", padx=10, pady=8)
        tk.Label(
            self.history_frame,
            text="Recent Calculations (click to load)",
            bg="#181b20",
            fg="#8b949e",
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        ).pack(fill=tk.X)

        self.history_listbox = tk.Listbox(
            self.history_frame,
            bg="#121417",
            fg="#e6edf3",
            selectbackground="#2c3340",
            relief=tk.FLAT,
            font=("Consolas", 10),
            height=5,
        )
        self.history_listbox.pack(fill=tk.X, pady=(4, 0))
        self.history_listbox.bind("<<ListboxSelect>>", self._load_from_history)

        pad_frame = tk.Frame(self.root, bg="#121417", padx=12, pady=6)
        pad_frame.pack(fill=tk.BOTH, expand=True)

        buttons = [
            [("sin", "sin("), ("cos", "cos("), ("tan", "tan("), ("log", "log("), ("ln", "ln(")],
            [("√", "sqrt("), ("x^y", "^"), ("x!", "!"), ("π", "π"), ("e", "e")],
            [("C", "CLEAR"), ("⌫", "BACK"), ("(", "("), (")", ")"), ("÷", "÷")],
            [("7", "7"), ("8", "8"), ("9", "9"), ("×", "×"), ("%", "%")],
            [("4", "4"), ("5", "5"), ("6", "6"), ("-", "-"), ("1/x", "1/(")],
            [("1", "1"), ("2", "2"), ("3", "3"), ("+", "+"), ("=", "EQUAL")],
            [("0", "0"), (".", "."), ("+/-", "NEGATE")],
        ]

        for r_idx, row in enumerate(buttons):
            pad_frame.rowconfigure(r_idx, weight=1)
            col_cursor = 0
            for label, action in row:
                colspan = 3 if label == "0" else 1
                pad_frame.columnconfigure(col_cursor, weight=1)
                if colspan > 1:
                    for c in range(1, colspan):
                        pad_frame.columnconfigure(col_cursor + c, weight=1)

                bg_color, fg_color = self._button_colors(label)
                btn = tk.Button(
                    pad_frame,
                    text=label,
                    command=lambda act=action: self._handle_action(act),
                    bg=bg_color,
                    fg=fg_color,
                    activebackground="#3a4354",
                    activeforeground="#ffffff",
                    relief=tk.FLAT,
                    font=("Segoe UI", 12, "bold" if label in {"=", "C"} else "normal"),
                    cursor="hand2",
                    takefocus=False,
                )
                btn.grid(
                    row=r_idx,
                    column=col_cursor,
                    columnspan=colspan,
                    sticky="nsew",
                    padx=3,
                    pady=3,
                )
                col_cursor += colspan

    def _button_colors(self, label: str) -> tuple[str, str]:
        if label == "=":
            return ("#2563eb", "#ffffff")
        if label in {"C", "⌫"}:
            return ("#3b1d24", "#ff7b72")
        if label in {"÷", "×", "-", "+", "^", "%", "1/x", "+/-"}:
            return ("#242b38", "#7cc4fa")
        if label in {"sin", "cos", "tan", "log", "ln", "√", "x!", "π", "e", "(", ")"}:
            return ("#1c212b", "#a5d6ff")
        return ("#2a303c", "#f0f6fc")

    def toggle_angle_mode(self):
        new_mode = "RAD" if self.evaluator.angle_mode == "DEG" else "DEG"
        self.evaluator.angle_mode = new_mode
        self.mode_var.set(new_mode)

    def toggle_history_panel(self):
        if self.history_frame.winfo_ismapped():
            self.history_frame.pack_forget()
        else:
            self.history_frame.pack(fill=tk.X, padx=12, pady=(0, 6))

    def _load_from_history(self, _event):
        selection = self.history_listbox.curselection()
        if not selection:
            return
        entry = self.history_listbox.get(selection[0])
        if "=" in entry:
            result_part = entry.split("=", 1)[1].strip()
            self.expression_var.set(result_part)
            self.result_var.set(result_part)

    def _handle_action(self, action: str):
        if action == "CLEAR":
            self.expression_var.set("")
            self.result_var.set("0")
            return

        if action == "BACK":
            current = self.expression_var.get()
            self.expression_var.set(current[:-1])
            return

        if action == "NEGATE":
            current = self.expression_var.get().strip()
            if not current:
                self.expression_var.set("-")
            elif current.startswith("-(") and current.endswith(")"):
                self.expression_var.set(current[2:-1])
            else:
                self.expression_var.set(f"-({current})")
            return

        if action == "EQUAL":
            self.calculate()
            return

        current = self.expression_var.get()
        self.expression_var.set(current + action)

    def calculate(self):
        expr = self.expression_var.get().strip()
        if not expr:
            return

        try:
            value = self.evaluator.evaluate(expr)
            if isinstance(value, float):
                if math.isnan(value) or math.isinf(value):
                    raise ValueError("Math domain error")
                formatted = f"{value:.10g}"
            else:
                formatted = str(value)

            self.result_var.set(formatted)
            record = f"{expr} = {formatted}"
            self.history.insert(0, record)
            self.history_listbox.insert(0, record)
        except Exception:
            self.result_var.set("Error")

    def _on_key_press(self, event):
        if event.keysym in {"Return", "KP_Enter"}:
            self.calculate()
            return "break"
        if event.keysym == "Escape":
            self._handle_action("CLEAR")
            return "break"
        if event.keysym == "BackSpace":
            self._handle_action("BACK")
            return "break"

        allowed_chars = set("0123456789.+-*/()^%!")
        if event.char and event.char in allowed_chars:
            self._handle_action(event.char)
            return "break"

    def _bind_keys(self):
        self.root.bind("<Key>", self._on_key_press)


if __name__ == "__main__":
    root = tk.Tk()
    app = AdvancedCalculatorGUI(root)
    root.mainloop()