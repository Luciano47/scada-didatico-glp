"""
SCADA DIDÁTICO — MONITORAMENTO VIRTUAL DE PLANTA GLP
Python 3 + Tkinter, sem dependências externas.

ATENÇÃO:
- É uma simulação visual educacional, não um sistema SCADA industrial.
- Não possui comunicação com PLC, sensores, válvulas, compressores ou redes.
- Valores, limites e dinâmica são fictícios; não são setpoints operacionais.
- Não usar para projetar, operar ou proteger instalações reais de GLP.
"""
import tkinter as tk
from tkinter import ttk
import random
import time
from collections import deque
from datetime import datetime

TICK_MS = 1000
MAX_HISTORY = 180

class ScadaDemo:
    def __init__(self, root):
        self.root = root
        root.title("SCADA didático — Planta GLP | Monitoramento virtual")
        root.geometry("1280x850")
        root.minsize(1050, 700)

        self.paused = False
        self.started = time.time()
        self.tanks = {
            "T-101": {"P": 4.0, "L": 55.0, "T": 22.0},
            "T-102": {"P": 3.6, "L": 42.0, "T": 21.5},
            "T-103": {"P": 3.2, "L": 35.0, "T": 21.0},
            "T-104": {"P": 3.8, "L": 48.0, "T": 22.5},
        }
        self.valves = {f"V-{n}": False for n in range(101, 113)}
        self.compressor = False
        self.history = {tag: {k: deque(maxlen=MAX_HISTORY) for k in ("P", "L", "T")}
                        for tag in self.tanks}
        self.events = deque(maxlen=100)
        self.last_alarm_state = set()
        self._build()
        self._record_sample()
        self._refresh()
        self._tick()

    def _build(self):
        header = tk.Frame(self.root, bg="#152b3c", padx=14, pady=10)
        header.pack(fill="x")
        tk.Label(header, text="SCADA • PLANTA GLP", bg="#152b3c", fg="white",
                 font=("TkDefaultFont", 18, "bold")).pack(side="left")
        tk.Label(header, text="DEMONSTRAÇÃO / SEM CONEXÃO INDUSTRIAL",
                 bg="#152b3c", fg="#ffcc80", font=("TkDefaultFont", 10, "bold")).pack(side="right")

        toolbar = ttk.Frame(self.root, padding=8)
        toolbar.pack(fill="x")
        self.status_label = ttk.Label(toolbar, text="● SIMULAÇÃO EM EXECUÇÃO")
        self.status_label.pack(side="left")
        ttk.Button(toolbar, text="Pausar / retomar", command=self.pause).pack(side="right")
        ttk.Button(toolbar, text="Reiniciar", command=self.reset).pack(side="right", padx=5)
        self.comp_button = ttk.Button(toolbar, text="Compressor virtual: DESLIGADO",
                                      command=self.toggle_compressor)
        self.comp_button.pack(side="right", padx=5)
        self.clock_label = ttk.Label(toolbar, text="")
        self.clock_label.pack(side="right", padx=14)

        main = ttk.Panedwindow(self.root, orient="horizontal")
        main.pack(fill="both", expand=True, padx=8, pady=4)
        left = ttk.Frame(main, padding=4)
        right = ttk.Frame(main, padding=4)
        main.add(left, weight=3)
        main.add(right, weight=2)

        pid_frame = ttk.LabelFrame(left, text="Diagrama sinóptico da planta", padding=4)
        pid_frame.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(pid_frame, bg="#f8fafc", height=400, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._draw_pid())

        inst_frame = ttk.LabelFrame(left, text="Instrumentação virtual", padding=6)
        inst_frame.pack(fill="x", pady=(6, 0))
        cols = ("tag", "pressure", "level", "temp", "state")
        self.table = ttk.Treeview(inst_frame, columns=cols, show="headings", height=5)
        definitions = [
            ("tag", "Tanque", 75), ("pressure", "Pressão (unid. fictícias)", 145),
            ("level", "Nível (%)", 85), ("temp", "Temperatura (°C simulados)", 165),
            ("state", "Estado didático", 150),
        ]
        for key, label, width in definitions:
            self.table.heading(key, text=label)
            self.table.column(key, width=width, anchor="center")
        self.table.pack(fill="x")

        alarm_frame = ttk.LabelFrame(right, text="Alarmes e eventos", padding=6)
        alarm_frame.pack(fill="both", expand=True)
        self.alarm_list = tk.Listbox(alarm_frame, height=8, font=("TkFixedFont", 9))
        self.alarm_list.pack(fill="both", expand=True)

        trend_frame = ttk.LabelFrame(right, text="Tendência de variáveis", padding=6)
        trend_frame.pack(fill="both", expand=True, pady=(6, 0))
        selectors = ttk.Frame(trend_frame)
        selectors.pack(fill="x")
        self.trend_tank = tk.StringVar(value="T-101")
        self.trend_var = tk.StringVar(value="P")
        ttk.Label(selectors, text="Tanque").pack(side="left")
        ttk.Combobox(selectors, textvariable=self.trend_tank, values=list(self.tanks),
                     state="readonly", width=8).pack(side="left", padx=4)
        ttk.Label(selectors, text="Variável").pack(side="left", padx=(8, 0))
        ttk.Combobox(selectors, textvariable=self.trend_var, values=["P", "L", "T"],
                     state="readonly", width=5).pack(side="left", padx=4)
        ttk.Button(selectors, text="Atualizar", command=self._draw_trend).pack(side="left", padx=4)
        self.trend_canvas = tk.Canvas(trend_frame, height=185, bg="white", highlightthickness=0)
        self.trend_canvas.pack(fill="both", expand=True, pady=5)
        self.trend_canvas.bind("<Configure>", lambda _e: self._draw_trend())

        footer = tk.Label(
            self.root,
            text="SIMULAÇÃO EDUCACIONAL. Instrumentos, alarmes, cores e comandos não são adequados para controle real de GLP.",
            bg="#fff1f0", fg="#8a1710", padx=8, pady=7, wraplength=1200
        )
        footer.pack(fill="x", padx=8, pady=(4, 8))

    def _log(self, message):
        self.events.appendleft(f"{datetime.now().strftime('%H:%M:%S')}  {message}")

    def _draw_valve(self, x, y, tag):
        color = "#198754" if self.valves[tag] else "#c62828"
        self.canvas.create_polygon(x-10, y-8, x, y, x-10, y+8,
                                   fill="white", outline=color, width=2, tags=("valve", tag))
        self.canvas.create_polygon(x+10, y-8, x, y, x+10, y+8,
                                   fill="white", outline=color, width=2, tags=("valve", tag))
        self.canvas.create_text(x, y-15, text=tag, fill=color,
                                font=("TkDefaultFont", 8, "bold"), tags=("valve", tag))
        self.canvas.tag_bind(tag, "<Button-1>", lambda _e, v=tag: self._toggle_valve(v))

    def _draw_pid(self):
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), 700)
        h = max(c.winfo_height(), 350)
        c.create_text(w/2, 14, text="ARMAZENAMENTO • INTERLIGAÇÃO • COMPRESSÃO (MODELO FICTÍCIO)",
                      font=("TkDefaultFont", 10, "bold"), fill="#243746")
        c.create_line(45, 55, w-45, 55, fill="#1876bd", width=4, arrow="last")
        c.create_text(50, 40, text="Coletor ilustrativo", anchor="w", fill="#1876bd")
        xs = [w*.13, w*.37, w*.61, w*.85]
        y = h*.42
        for i, (tag, x) in enumerate(zip(self.tanks, xs)):
            c.create_line(x, 55, x, y-42, fill="#1876bd", width=4)
            self._draw_valve(x, (55+y-42)/2, f"V-{101+i}")
            # Tank silhouette and illustrative level fill
            c.create_oval(x-53, y-29, x-40, y+29, fill="#e8edf0", outline="#56616a", width=2)
            c.create_rectangle(x-46, y-29, x+46, y+29, fill="#f2f5f7", outline="#56616a", width=2)
            c.create_oval(x+40, y-29, x+53, y+29, fill="#e8edf0", outline="#56616a", width=2)
            level = self.tanks[tag]["L"]
            fill_h = 52*level/100
            c.create_rectangle(x-43, y+26-fill_h, x+43, y+26,
                               fill="#78bde8", outline="")
            c.create_text(x, y, text=tag, font=("TkDefaultFont", 10, "bold"), fill="#1b2c38")
            s = self.tanks[tag]
            c.create_text(x, y+42, text=f'P:{s["P"]:.1f}  L:{s["L"]:.0f}%  T:{s["T"]:.1f}°C',
                          font=("TkDefaultFont", 8), fill="#273746")
        link_y = h*.68
        for i in range(3):
            c.create_line(xs[i], y+30, xs[i], link_y, fill="#1876bd", width=4)
            c.create_line(xs[i], link_y, xs[i+1], link_y, fill="#1876bd", width=4)
            self._draw_valve((xs[i]+xs[i+1])/2, link_y, f"V-{105+i}")
        # Virtual compressor branch
        cx, cy = w*.5, h*.87
        c.create_line(xs[1], link_y, xs[1], cy, fill="#d58b00", width=4)
        c.create_line(xs[1], cy, cx-82, cy, fill="#d58b00", width=4)
        self._draw_valve(cx-100, cy, "V-108")
        c.create_rectangle(cx-80, cy-21, cx+80, cy+21, fill="#e8f1e5", outline="#536b54", width=2)
        c.create_text(cx, cy, text=f"COMPRESSOR VIRTUAL {'LIGADO' if self.compressor else 'DESLIGADO'}",
                      font=("TkDefaultFont", 8, "bold"))
        c.create_text(w-8, h-8, text="Clique nas válvulas para alterar o estado virtual",
                      anchor="e", fill="#555", font=("TkDefaultFont", 8))

    def _toggle_valve(self, tag):
        self.valves[tag] = not self.valves[tag]
        self._log(f"{tag} {'ABERTA' if self.valves[tag] else 'FECHADA'} (virtual)")
        self._refresh()

    def toggle_compressor(self):
        self.compressor = not self.compressor
        self.comp_button.config(text=f"Compressor virtual: {'LIGADO' if self.compressor else 'DESLIGADO'}")
        self._log(f"Compressor virtual {'ligado' if self.compressor else 'desligado'}")
        self._refresh()

    def pause(self):
        self.paused = not self.paused
        self.status_label.config(text="● SIMULAÇÃO PAUSADA" if self.paused else "● SIMULAÇÃO EM EXECUÇÃO")

    def reset(self):
        self.paused = False
        self.status_label.config(text="● SIMULAÇÃO EM EXECUÇÃO")
        initial = [(4.0,55,22.0),(3.6,42,21.5),(3.2,35,21.0),(3.8,48,22.5)]
        for tag, values in zip(self.tanks, initial):
            self.tanks[tag] = {"P": values[0], "L": values[1], "T": values[2]}
            for key in self.history[tag]:
                self.history[tag][key].clear()
        for v in self.valves:
            self.valves[v] = False
        self.compressor = False
        self.last_alarm_state = set()
        self.comp_button.config(text="Compressor virtual: DESLIGADO")
        self._log("Simulação reiniciada")
        self._refresh()

    def _alarms(self, tag, s):
        alarms = []
        if s["P"] > 8.0: alarms.append("pressão alta*")
        if s["P"] < 1.0: alarms.append("pressão baixa*")
        if s["L"] > 90.0: alarms.append("nível alto*")
        if s["L"] < 10.0: alarms.append("nível baixo*")
        if s["T"] > 40.0: alarms.append("temperatura alta*")
        if s["T"] < 0.0: alarms.append("temperatura baixa*")
        return alarms

    def _record_sample(self):
        for tag, s in self.tanks.items():
            for key in ("P", "L", "T"):
                self.history[tag][key].append(s[key])

    def _refresh(self):
        for item in self.table.get_children():
            self.table.delete(item)
        active = []
        for tag, s in self.tanks.items():
            alarms = self._alarms(tag, s)
            state = ", ".join(alarms) if alarms else "Normal (simulado)"
            self.table.insert("", "end", values=(tag, f'{s["P"]:.2f}', f'{s["L"]:.1f}',
                                                   f'{s["T"]:.1f}', state))
            active.extend(f"{tag}: {a}" for a in alarms)
        self.alarm_list.delete(0, "end")
        if active:
            for item in active: self.alarm_list.insert("end", "ALERTA DIDÁTICO • " + item)
        else:
            self.alarm_list.insert("end", "Nenhum alarme didático ativo.")
        self.alarm_list.insert("end", "— Eventos recentes —")
        for event in list(self.events)[:25]:
            self.alarm_list.insert("end", event)
        self.clock_label.config(text=datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
        self.comp_button.config(text=f"Compressor virtual: {'LIGADO' if self.compressor else 'DESLIGADO'}")
        self._draw_pid()
        self._draw_trend()

    def _draw_trend(self):
        c = self.trend_canvas
        c.delete("all")
        w = max(c.winfo_width(), 300)
        h = max(c.winfo_height(), 150)
        tag, metric = self.trend_tank.get(), self.trend_var.get()
        values = list(self.history.get(tag, {}).get(metric, []))
        label = {"P":"Pressão (unid. fictícias)", "L":"Nível (%)", "T":"Temperatura (°C simulados)"}.get(metric, "")
        c.create_text(8, 8, text=f"{tag} — {label}", anchor="nw", fill="#243746")
        left, right, top, bottom = 42, w-12, 32, h-25
        c.create_line(left, top, left, bottom, fill="#777")
        c.create_line(left, bottom, right, bottom, fill="#777")
        for i in range(1, 4):
            yy = top + (bottom-top)*i/4
            c.create_line(left, yy, right, yy, fill="#e1e5e8")
        if len(values) >= 2:
            lo, hi = min(values), max(values)
            if hi-lo < 0.01:
                hi, lo = hi+1, lo-1
            coords = []
            for i, val in enumerate(values):
                x = left + (right-left)*i/(len(values)-1)
                y = bottom - (val-lo)/(hi-lo)*(bottom-top)
                coords.extend((x, y))
            c.create_line(*coords, fill="#1479c9", width=2, smooth=False)
            c.create_text(right, top+3, text=f"{values[-1]:.2f}", anchor="ne", fill="#1479c9")
        else:
            c.create_text(w/2, h/2, text="Coletando amostras...", fill="#666")

    def _tick(self):
        if not self.paused:
            for s in self.tanks.values():
                # Variações aleatórias para dar vida ao painel; não modelam a física do GLP.
                s["P"] = max(0.2, min(9.8, s["P"] + random.uniform(-0.08, 0.08)))
                s["L"] = max(0, min(100, s["L"] + random.uniform(-0.12, 0.12)))
                s["T"] = max(-5, min(55, s["T"] + random.uniform(-0.2, 0.2)))
            # Efeito didático do compressor ligado: pressão sobe aos poucos.
            if self.compressor:
                for s in self.tanks.values():
                    s["P"] = max(0.2, min(9.8, s["P"] + 0.03))
            self._record_sample()
            # Registra no histórico de eventos só os alarmes NOVOS
            alarm_state = set()
            for tag, s in self.tanks.items():
                for alarm in self._alarms(tag, s):
                    alarm_state.add(f"{tag}: {alarm}")
            for alarm in sorted(alarm_state - self.last_alarm_state):
                self._log("ALARME DIDÁTICO • " + alarm)
            self.last_alarm_state = alarm_state
            self._refresh()
        self.root.after(TICK_MS, self._tick)

if __name__ == "__main__":
    root = tk.Tk()
    try:
        ttk.Style().theme_use("clam")
    except tk.TclError:
        pass
    ScadaDemo(root)
    root.mainloop()
