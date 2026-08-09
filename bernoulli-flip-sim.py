# =============================================================================
#  SIMULACIÓN DE VOLADO - Clase de Simulación
#  Compatibilidad: Python 3.10+ incluyendo 3.14, pygame / pygame-ce
#
#  INSTALACIÓN:
#    pip install pygame        (o:  pip install pygame-ce)
#
#  EJECUCIÓN:
#    python volado_simulacion.py
#
#  CONTROLES:
#    [C] / botón CARA  → predecir cara y lanzar
#    [X] / botón CRUZ  → predecir cruz y lanzar
#    [A] / botón AUTO  → simulación automática continua
#    [R] / botón RESET → reiniciar estadísticas
#    [ESC]             → salir
# =============================================================================

import pygame
import random
import math
import sys
from collections import deque


ANCHO, ALTO = 1100, 750
FPS         = 60


NEGRO      = ( 10,  10,  20)
GRIS_OSC   = ( 20,  22,  40)
GRIS_MED   = ( 40,  44,  70)
BLANCO     = (255, 255, 255)
CYAN       = (  0, 220, 255)
MAGENTA    = (220,   0, 255)
VERDE      = (  0, 255, 140)
ROJO       = (255,  60,  80)
AMARILLO   = (255, 220,   0)
NARANJA    = (255, 140,   0)
AZUL_CLARO = (100, 180, 255)


ESPERA    = "espera"
ANIMANDO  = "animando"
RESULTADO = "resultado"


MSG_ACIERTO = ["¡EXCELLENT!", "¡INCREDIBLE!", "¡AMAZING!", "¡PERFECT!",
               "¡UNSTOPPABLE!", "¡LEGENDARY!", "¡MASTER!", "¡ON FIRE!"]
MSG_FALLO   = ["OOPS!", "TRY AGAIN!", "BAD LUCK!", "STREAK LOST!", "GAME OVER!"]




def clamp(v, lo, hi):
    """Limita v al rango [lo, hi]. Evita valores complejos en exponentes."""
    return max(lo, min(hi, v))

def color_seguro(r, g, b):
    """
    Devuelve una tupla RGB con valores enteros en [0, 255].
    Necesario en pygame-ce bajo Python 3.14 donde la multiplicación
    float × int puede producir floats fuera del rango esperado.
    """
    return (
        max(0, min(255, int(r))),
        max(0, min(255, int(g))),
        max(0, min(255, int(b))),
    )



class SimulacionVolado:
    """
    Simulación interactiva del volado (experimento de Bernoulli).

    TEORÍA:
      • P(cara) = P(cruz) = 0.5
      • P(acertar n veces seguidas) = (1/2)^n
      • Ley de Grandes Números: frecuencia relativa → 0.5 cuando n → ∞
    """


    def __init__(self):
        pygame.init()
        pygame.display.set_caption("◈ Simulación de Volado – Probabilidad")
        self.pantalla = pygame.display.set_mode((ANCHO, ALTO))
        self.reloj    = pygame.time.Clock()


        self.f_titulo  = pygame.font.SysFont("Consolas", 36, bold=True)
        self.f_grande  = pygame.font.SysFont("Consolas", 52, bold=True)
        self.f_media   = pygame.font.SysFont("Consolas", 26, bold=True)
        self.f_normal  = pygame.font.SysFont("Consolas", 20)
        self.f_pequena = pygame.font.SysFont("Consolas", 15)
        self.f_enorme  = pygame.font.SysFont("Consolas", 68, bold=True)
        self.f_xgrande = pygame.font.SysFont("Consolas", 42, bold=True)


        self.total     = 0
        self.aciertos  = 0
        self.fallos    = 0
        self.racha     = 0
        self.mejor     = 0
        self.historial = deque(maxlen=30)   
        self.pct_hist  = []                 

  
        self.estado   = ESPERA
        self.eleccion = None   
        self.resultado= None
        self.acerto   = None


        self.angulo   = 0.0
        self.vel_giro = 0.0
        self.t_anim   = 0.0
        self.dur_anim = 3.0
        self.mon_x    = ANCHO // 2
        self.mon_y    = 320.0
        self.radio    = 80


        self.msg_texto  = ""
        self.msg_timer  = 0.0
        self.msg_escala = 1.0
        self.msg_color  = BLANCO
        self.shake      = [0.0, 0.0]
        self.particulas = []

        self.btn_cara  = pygame.Rect(190, 610, 200, 55)
        self.btn_cruz  = pygame.Rect(710, 610, 200, 55)
        self.btn_auto  = pygame.Rect(460, 610, 180, 55)
        self.btn_reset = pygame.Rect( 20,  20, 120, 38)

        self.modo_auto  = False
        self.auto_timer = 0.0
        self.auto_inter = 0.9   



    def lanzar(self, eleccion):
        """Inicia un lanzamiento con la elección del usuario."""
        if self.estado != ESPERA:
            return
        self.eleccion = eleccion
        self.estado   = ANIMANDO
        self.angulo   = 0.0   
        self.vel_giro = 26.0
        self.t_anim   = 0.0

        self.resultado = "cara" if random.random() < 0.5 else "cruz"

    def _finalizar(self):
        """Actualiza estadísticas y prepara mensajes al terminar la animación."""
        self.total += 1
        self.acerto = (self.eleccion == self.resultado)
        self.historial.append((self.resultado, self.acerto))

        if self.acerto:
            self.aciertos += 1
            self.racha    += 1
            self.mejor     = max(self.mejor, self.racha)
            idx = min(self.racha - 1, len(MSG_ACIERTO) - 1)
            self.msg_texto  = MSG_ACIERTO[idx]
            self.msg_color  = CYAN if self.racha >= 6 else AMARILLO if self.racha >= 3 else VERDE
            self.msg_timer  = 2.4
            self.msg_escala = 2.0
            self._spawn_particulas(VERDE, 40)
        else:
            self.fallos  += 1
            self.racha    = 0
            self.msg_texto  = random.choice(MSG_FALLO)
            self.msg_color  = ROJO
            self.msg_timer  = 1.8
            self.msg_escala = 1.6
            self._spawn_particulas(ROJO, 18)
            self.shake = [9.0, 0.0]

        self.pct_hist.append((self.aciertos / self.total) * 100)
        self.estado = RESULTADO

    def resetear(self):
        """Reinicia todo."""
        self.total = self.aciertos = self.fallos = self.racha = self.mejor = 0
        self.historial.clear()
        self.pct_hist.clear()
        self.estado     = ESPERA
        self.msg_timer  = 0.0
        self.particulas = []
        self.modo_auto  = False
        self.angulo     = 0.0



    def _spawn_particulas(self, color, n):
        """Crea n partículas que explotan desde el centro de la moneda."""
        for _ in range(n):
            a  = random.uniform(0, 2 * math.pi)
            sp = random.uniform(80, 240)
            self.particulas.append({
                'x': float(self.mon_x),
                'y': float(self.mon_y),
                'vx': math.cos(a) * sp,
                'vy': math.sin(a) * sp - 60.0,
                'vida': random.uniform(0.5, 1.4),
                'max':  random.uniform(0.5, 1.4),
                'r':    random.randint(3, 7),
                'cr':   float(color[0]),  
                'cg':   float(color[1]),
                'cb':   float(color[2]),
            })

    def _act_particulas(self, dt):
        vivas = []
        for p in self.particulas:
            p['vida'] -= dt
            if p['vida'] > 0:
                p['x']  += p['vx'] * dt
                p['y']  += p['vy'] * dt
                p['vy'] += 200 * dt 
                vivas.append(p)
        self.particulas = vivas

    def _draw_particulas(self):
        for p in self.particulas:
            alpha = clamp(p['vida'] / p['max'], 0.0, 1.0)
            c = color_seguro(p['cr'] * alpha, p['cg'] * alpha, p['cb'] * alpha)
            pygame.draw.circle(self.pantalla, c,
                               (int(p['x']), int(p['y'])), p['r'])



    def actualizar(self, dt):
        """Lógica por fotograma."""

 
        self.shake[0] *= 0.82
        self.shake[1] *= 0.82

    
        self._act_particulas(dt)

        if self.msg_timer > 0:
            self.msg_timer  -= dt
            self.msg_escala  = max(1.0, self.msg_escala - 4.0 * dt)

        if self.modo_auto:
            self.auto_timer += dt
            if self.estado == ESPERA and self.auto_timer >= self.auto_inter:
                self.auto_timer = 0.0
                self.lanzar(random.choice(["cara", "cruz"]))
            if self.estado == RESULTADO and self.auto_timer >= 0.3:
                self.auto_timer = 0.0
                self.estado = ESPERA

        if self.estado == ANIMANDO:
            self.t_anim += dt

            prog = clamp(self.t_anim / self.dur_anim, 0.0, 1.0)
            base = 1.0 - prog         
            self.vel_giro = 26.0 * (base ** 1.5)   

            self.angulo = float(self.angulo) + self.vel_giro   

            t_norm = clamp(self.t_anim / self.dur_anim, 0.0, 1.0)
            self.mon_y = 320.0 - 80.0 * math.sin(math.pi * t_norm)

            if self.t_anim >= self.dur_anim:
                self.mon_y = 320.0
                self._finalizar()



    def dibujar(self):
        ox = int(self.shake[0])
        oy = int(self.shake[1])

        self.pantalla.fill(NEGRO)
        self._draw_grid()
        self._draw_stats(ox, oy)
        self._draw_centro(ox, oy)
        self._draw_historial(ox, oy)
        self._draw_particulas()

        if self.msg_timer > 0:
            self._draw_mensaje(ox, oy)

        self._boton(self.btn_reset, "RESET", NARANJA, ox, oy)
        pygame.display.flip()


    def _draw_grid(self):
        for x in range(0, ANCHO, 50):
            pygame.draw.line(self.pantalla, (15, 18, 35), (x, 0), (x, ALTO), 1)
        for y in range(0, ALTO, 50):
            pygame.draw.line(self.pantalla, (15, 18, 35), (0, y), (ANCHO, y), 1)


    def _draw_stats(self, ox, oy):
        px, py = 20 + ox, 75 + oy
        pw, ph = 270, 540
        rect = pygame.Rect(px, py, pw, ph)
        pygame.draw.rect(self.pantalla, GRIS_OSC, rect, border_radius=12)
        pygame.draw.rect(self.pantalla, CYAN,     rect, 1, border_radius=12)

        self._txt(self.f_media, "◈ ESTADÍSTICAS", px + 14, py + 14, CYAN)

        y = py + 55
        s = 48

        filas = [
            ("LANZAMIENTOS", str(self.total),    BLANCO),
            ("ACIERTOS",     str(self.aciertos), VERDE),
            ("FALLOS",       str(self.fallos),   ROJO),
        ]
        for lbl, val, col in filas:
            self._txt(self.f_pequena, lbl, px + 14, y, GRIS_MED)
            self._txt(self.f_xgrande, val, px + pw - 14, y - 5, col, "right")
            pygame.draw.line(self.pantalla, GRIS_MED,
                             (px + 10, y + 30), (px + pw - 10, y + 30), 1)
            y += s


        pct = (self.aciertos / self.total * 100) if self.total > 0 else 0.0
        col_pct = VERDE if pct >= 50 else ROJO
        self._txt(self.f_pequena, "% ACIERTO", px + 14, y, GRIS_MED)
        self._txt(self.f_xgrande, f"{pct:.1f}%", px + pw - 14, y - 5, col_pct, "right")
        pygame.draw.line(self.pantalla, GRIS_MED,
                         (px + 10, y + 30), (px + pw - 10, y + 30), 1)
        y += s


        bw = pw - 28
        pygame.draw.rect(self.pantalla, GRIS_MED, (px + 14, y, bw, 10), border_radius=5)
        fw = int(bw * pct / 100)
        if fw > 0:
            pygame.draw.rect(self.pantalla, col_pct, (px + 14, y, fw, 10), border_radius=5)
        y += 24


        col_r = CYAN if self.racha >= 6 else AMARILLO if self.racha >= 3 else (VERDE if self.racha > 0 else BLANCO)
        self._txt(self.f_pequena, "RACHA ACTUAL", px + 14, y, GRIS_MED)
        self._txt(self.f_xgrande, str(self.racha), px + pw - 14, y - 5, col_r, "right")
        pygame.draw.line(self.pantalla, GRIS_MED,
                         (px + 10, y + 30), (px + pw - 10, y + 30), 1)
        y += s

        self._txt(self.f_pequena, "MEJOR RACHA", px + 14, y, GRIS_MED)
        self._txt(self.f_xgrande, str(self.mejor), px + pw - 14, y - 5, MAGENTA, "right")
        pygame.draw.line(self.pantalla, GRIS_MED,
                         (px + 10, y + 30), (px + pw - 10, y + 30), 1)
        y += s + 6

  
        prob = (0.5 ** self.racha) * 100 if self.racha > 0 else 100.0
        self._txt(self.f_pequena, "PROB. MANTENER RACHA", px + 14, y, CYAN)
        y += 20
        self._txt(self.f_pequena, f"P=(0.5)^{self.racha} = {prob:.2f}%", px + 14, y, AMARILLO)
        y += 20
        bw2 = pw - 28
        pygame.draw.rect(self.pantalla, GRIS_MED, (px + 14, y, bw2, 8), border_radius=4)
        fw2 = int(bw2 * prob / 100)
        if fw2 > 0:
            pygame.draw.rect(self.pantalla, CYAN, (px + 14, y, fw2, 8), border_radius=4)
        y += 26

        nivel, col_n = self._nivel()
        self._txt(self.f_pequena, "NIVEL:", px + 14, y, GRIS_MED)
        self._txt(self.f_media, nivel, px + 90, y - 2, col_n)

    def _nivel(self):
        tabla = [
            (20, "DIOS DEL VOLADO", NARANJA),
            (12, "LEGENDARIO",      MAGENTA),
            ( 8, "MAESTRO",         AMARILLO),
            ( 5, "EXPERTO",         CYAN),
            ( 3, "APRENDIZ",        VERDE),
            ( 0, "NOVATO",          BLANCO),
        ]
        for minimo, nombre, color in tabla:
            if self.racha >= minimo:
                return nombre, color
        return "NOVATO", BLANCO



    def _draw_centro(self, ox, oy):
        cx = ANCHO // 2

        self._txt(self.f_titulo, " SIMULACIÓN DE VOLADO ",
                  cx + ox, 28 + oy, CYAN, "center")
        self._txt(self.f_pequena,
                  "Experimento de Bernoulli  ·  p=0.5  ·  Ley de Grandes Números",
                  cx + ox, 68 + oy, GRIS_MED, "center")

        self._draw_moneda(ox, oy)

        if self.estado == ESPERA:
            self._txt(self.f_media, "¿ CARA  o  CRUZ ?",
                      cx + ox, 438 + oy, AZUL_CLARO, "center")
            self._txt(self.f_pequena, "Elige tu predicción antes de lanzar",
                      cx + ox, 466 + oy, GRIS_MED, "center")

        elif self.estado == ANIMANDO:
            puntos = "." * (int(self.t_anim * 3) % 4)
            self._txt(self.f_media, f" LANZANDO{puntos}",
                      cx + ox, 444 + oy, AMARILLO, "center")

        elif self.estado == RESULTADO:
            col_r = VERDE if self.acerto else ROJO
            self._txt(self.f_media, f"Salió: {self.resultado.upper()}",
                      cx + ox, 438 + oy, BLANCO, "center")
            txt = "✓ ACERTASTE" if self.acerto else "✗ FALLASTE"
            self._txt(self.f_xgrande, txt, cx + ox, 462 + oy, col_r, "center")
            if not self.modo_auto:
                self._txt(self.f_pequena, "Presiona CARA o CRUZ para continuar",
                          cx + ox, 502 + oy, GRIS_MED, "center")

        m = pygame.mouse.get_pos()
        hc = self.btn_cara.collidepoint(m)
        hx = self.btn_cruz.collidepoint(m)
        ha = self.btn_auto.collidepoint(m)

        cc = VERDE  if (self.eleccion == "cara" and self.estado != ESPERA) else (CYAN    if hc else GRIS_MED)
        cx2= MAGENTA if (self.eleccion == "cruz" and self.estado != ESPERA) else (MAGENTA if hx else GRIS_MED)
        ca = AMARILLO if self.modo_auto else (NARANJA if ha else GRIS_MED)

        self._boton(pygame.Rect(self.btn_cara.x + ox, self.btn_cara.y + oy, 200, 55), "● CARA", cc)
        self._boton(pygame.Rect(self.btn_cruz.x + ox, self.btn_cruz.y + oy, 200, 55), "● CRUZ", cx2)
        lbl_a = " AUTO ON" if self.modo_auto else " AUTO"
        self._boton(pygame.Rect(self.btn_auto.x + ox, self.btn_auto.y + oy, 180, 55), lbl_a, ca)


    def _draw_moneda(self, ox, oy):
        """
        Ilusión 3D: el diámetro horizontal varía como |cos(ángulo)|.
        TODA la aritmética usa float para evitar TypeError en Python 3.14.
        """
        mx = self.mon_x + ox
        my = int(self.mon_y) + oy
        r  = self.radio


        ang_rad = math.radians(float(self.angulo) % 360.0)
        cos_val = math.cos(ang_rad)                   
        escala  = abs(cos_val)
        ancho   = max(5, int(r * escala))

        mostrando_cara = cos_val >= 0

        if self.estado == RESULTADO:
            mostrando_cara = (self.resultado == "cara")

        if mostrando_cara:
            col_fondo = ( 30, 110, 170)
            col_borde = CYAN
        else:
            col_fondo = (110,  25, 140)
            col_borde = MAGENTA


        pygame.draw.ellipse(self.pantalla, (5, 5, 15),
                            (mx - ancho - 4, my + r - 12, (ancho + 4) * 2, 20))

        rect_m = pygame.Rect(mx - ancho, my - r, ancho * 2, r * 2)
        pygame.draw.ellipse(self.pantalla, col_fondo, rect_m)
        pygame.draw.ellipse(self.pantalla, col_borde, rect_m, 3)

        if ancho > 28:
            etiq = "CARA" if mostrando_cara else "CRUZ"
            self._txt(self.f_media, etiq, mx, my - 10, BLANCO, "center")
            if mostrando_cara:
                pygame.draw.circle(self.pantalla, col_borde, (mx, my + 10), 16, 2)
            else:
                for ang in (45, 135):
                    r2 = math.radians(ang)
                    x1 = mx + int(math.cos(r2) * 18)
                    y1 = my + 10 + int(math.sin(r2) * 18)
                    x2 = mx - int(math.cos(r2) * 18)
                    y2 = my + 10 - int(math.sin(r2) * 18)
                    pygame.draw.line(self.pantalla, col_borde, (x1, y1), (x2, y2), 3)


    def _draw_historial(self, ox, oy):
        px, py = ANCHO - 290 + ox, 75 + oy
        pw, ph = 270, 540
        rect = pygame.Rect(px, py, pw, ph)
        pygame.draw.rect(self.pantalla, GRIS_OSC, rect, border_radius=12)
        pygame.draw.rect(self.pantalla, MAGENTA,  rect, 1, border_radius=12)

        self._txt(self.f_media, "◈ HISTORIAL", px + 14, py + 14, MAGENTA)

        gx, gy = px + 10, py + 54
        gw, gh = pw - 20, 95
        pygame.draw.rect(self.pantalla, GRIS_MED, (gx, gy, gw, gh), border_radius=5)

        y50 = gy + gh // 2
        pygame.draw.line(self.pantalla, AMARILLO, (gx, y50), (gx + gw, y50), 1)
        self._txt(self.f_pequena, "50%", gx + gw - 30, y50 - 14, AMARILLO)

        datos = self.pct_hist[-(gw):]
        if len(datos) >= 2:
            pts = []
            for i, v in enumerate(datos):
                px2 = gx + int(i * gw / max(len(datos) - 1, 1))
                py2 = gy + gh - int(clamp(v, 0, 100) * gh / 100)
                pts.append((px2, py2))
            pygame.draw.lines(self.pantalla, CYAN, False, pts, 2)

        self._txt(self.f_pequena, "% acierto en el tiempo",
                  px + 14, gy + gh + 4, GRIS_MED)

        self._txt(self.f_pequena, "ÚLTIMOS 30:", px + 14, py + 175, GRIS_MED)
        ry = py + 196
        col = 0
        for (res, acerto) in list(self.historial):
            cx2 = px + 14 + (col % 10) * 24
            fy  = ry + (col // 10) * 27
            col_ic = VERDE if acerto else ROJO
            sim    = "C" if res == "cara" else "X"
            ic = pygame.Rect(cx2, fy, 20, 21)
            pygame.draw.rect(self.pantalla, GRIS_MED, ic, border_radius=3)
            pygame.draw.rect(self.pantalla, col_ic,   ic, 1, border_radius=3)
            self._txt(self.f_pequena, sim, ic.centerx, ic.y + 4, col_ic, "center")
            col += 1

        ty = py + 338
        self._txt(self.f_pequena, "TABLA PROB. DE RACHA", px + 14, ty, CYAN)
        ty += 20
        self._txt(self.f_pequena, f"{'N':<8}{'P(racha)':>10}{'1 en N':>8}",
                  px + 14, ty, GRIS_MED)
        ty += 16
        pygame.draw.line(self.pantalla, GRIS_MED,
                         (px + 10, ty), (px + pw - 10, ty), 1)
        ty += 4
        for n in range(1, 9):
            prob  = (0.5 ** n) * 100
            en1   = 2 ** n
            flecha = " ◄" if n == self.racha else ""
            col_fila = CYAN if n == self.racha else (VERDE if n < self.racha else BLANCO)
            linea = f"{n:<8}{prob:>9.2f}%{en1:>6}{flecha}"
            self._txt(self.f_pequena, linea, px + 14, ty, col_fila)
            ty += 18


    def _draw_mensaje(self, ox, oy):
        cx = ANCHO // 2 + ox
        cy = 200       + oy
        esc = self.msg_escala
        sup = self.f_enorme.render(self.msg_texto, True, self.msg_color)
        if abs(esc - 1.0) > 0.02:
            nw = int(sup.get_width()  * esc)
            nh = int(sup.get_height() * esc)
            if nw > 0 and nh > 0:
                sup = pygame.transform.scale(sup, (nw, nh))
        r = sup.get_rect(center=(cx, cy))
        self.pantalla.blit(sup, r)


    def _txt(self, fuente, texto, x, y, color, alinear="left"):
        sup = fuente.render(texto, True, color)
        if alinear == "center":
            self.pantalla.blit(sup, sup.get_rect(center=(x, y)))
        elif alinear == "right":
            self.pantalla.blit(sup, sup.get_rect(topright=(x, y)))
        else:
            self.pantalla.blit(sup, (x, y))

    def _boton(self, rect, texto, color, ox=0, oy=0):
        r = pygame.Rect(rect.x, rect.y, rect.w, rect.h)
        pygame.draw.rect(self.pantalla, GRIS_OSC, r, border_radius=8)
        pygame.draw.rect(self.pantalla, color,    r, 2, border_radius=8)
        self._txt(self.f_normal, texto, r.centerx, r.centery - 9, color, "center")



    def eventos(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return False
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE: return False
                if e.key == pygame.K_c:  self._click_cara()
                if e.key == pygame.K_x:  self._click_cruz()
                if e.key == pygame.K_r:  self.resetear()
                if e.key == pygame.K_a:  self._toggle_auto()
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                p = e.pos
                if self.btn_cara.collidepoint(p):  self._click_cara()
                elif self.btn_cruz.collidepoint(p): self._click_cruz()
                elif self.btn_auto.collidepoint(p): self._toggle_auto()
                elif self.btn_reset.collidepoint(p):self.resetear()
        return True

    def _click_cara(self):
        if self.estado == RESULTADO:
            self.estado = ESPERA
        self.lanzar("cara")

    def _click_cruz(self):
        if self.estado == RESULTADO:
            self.estado = ESPERA
        self.lanzar("cruz")

    def _toggle_auto(self):
        self.modo_auto  = not self.modo_auto
        self.auto_timer = 0.0
        if not self.modo_auto:
            self.estado = ESPERA



    def ejecutar(self):
        corriendo = True
        while corriendo:
            dt = self.reloj.tick(FPS) / 1000.0
            dt = min(dt, 0.05)          
            corriendo = self.eventos()
            self.actualizar(dt)
            self.dibujar()
        pygame.quit()
        sys.exit()



if __name__ == "__main__":
    print("=" * 60)
    print("  SIMULACIÓN DE VOLADO ")
    print("=" * 60)
    print("  [C] CARA  [X] CRUZ  [A] AUTO  [R] RESET  [ESC] Salir")
    print("=" * 60)
    print("  Conceptos demostrados:")
    print("    P(cara) = P(cruz) = 0.5  (Bernoulli)")
    print("    P(n aciertos seguidos) = (0.5)^n")
    print("    Ley de Grandes Números: frecuencia → 0.5")
    print("=" * 60)
    SimulacionVolado().ejecutar()
