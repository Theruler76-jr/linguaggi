import pygame
import sys
from math import dist

import shared

from Automaton import (
    Arc,
    Automaton,
    Node,
    arcs,
    nodes,
)
from helpers import load_blip_sounds, load_fonts, play_blip, text
from palette import background_color, light_color, medium_color, active_color


pygame.display.init()
pygame.mixer.init()
load_blip_sounds()

pygame.font.init()
load_fonts()

shared.DISPLAY_WIDTH = pygame.display.Info().current_w
shared.DISPLAY_HEIGHT = pygame.display.Info().current_h
display = pygame.display.set_mode((shared.DISPLAY_WIDTH, shared.DISPLAY_HEIGHT))
pygame.display.set_caption("DFA Sandbox")

clock = pygame.time.Clock()
FPS = 60

automaton = Automaton()

hovered_node = None
selected_node = None

node_from = None
node_to = None

connecting = False

moving = False
offset = [0, 0]

help_visible = False

help_items = [
    ("F1", "Open or close this help menu"),
    ("Escape", "Close help, or exit the application"),
    ("Left mouse", "Create a node, or drag a node to move it"),
    ("Middle mouse", "Toggle the hovered node as accepting"),
    ("Right mouse", "Drag between nodes to create an arc"),
    ("Letter keys", "Add transitions to a hovered arc"),
    ("Space", "Start or stop processing the string"),
    ("+ / -", "Increase / decrease automaton speed"),
    ("Backspace", "Remove a hovered arc or hovered node"),
]


def draw_help_menu(surface):
    panel_width = min(700, shared.DISPLAY_WIDTH - 80)
    panel_height = min(560, shared.DISPLAY_HEIGHT - 80)
    panel_x = (shared.DISPLAY_WIDTH - panel_width) // 2
    panel_y = (shared.DISPLAY_HEIGHT - panel_height) // 2

    overlay = pygame.Surface((shared.DISPLAY_WIDTH, shared.DISPLAY_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 150))
    surface.blit(overlay, (0, 0))

    pygame.draw.rect(surface, background_color, (panel_x, panel_y, panel_width, panel_height), 0, 16)
    pygame.draw.rect(surface, light_color, (panel_x, panel_y, panel_width, panel_height), 4, 16)

    text(surface, (shared.DISPLAY_WIDTH / 2, panel_y + 48), "DFA Sandbox", 42, active_color, anti_aliased=True, is_centered=True)

    row_start = panel_y + 105
    row_spacing = min(48, (panel_height - 150) // len(help_items))
    key_width = 180

    for index, (key, description) in enumerate(help_items):
        y = row_start + index * row_spacing
        text(surface, (panel_x + 40, y), key, 22, medium_color, anti_aliased=True)
        text(surface, (panel_x + 40 + key_width, y), description, 22, light_color, anti_aliased=True)

    text(surface, (shared.DISPLAY_WIDTH / 2, panel_y + panel_height - 38), "Press F1 or Escape to close", 20, medium_color, anti_aliased=True, is_centered=True)


while True:
    mouse_x, mouse_y = pygame.mouse.get_pos()
    events = pygame.event.get()

    for event in events:
        if event.type == pygame.QUIT:
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F1:
                help_visible = not help_visible
                moving = False
                selected_node = None
                offset = [0, 0]
                connecting = False
                node_from = None
                node_to = None

            elif event.key == pygame.K_ESCAPE and help_visible:
                help_visible = False

            elif event.key == pygame.K_ESCAPE:
                sys.exit()

            elif help_visible:
                continue

            elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                automaton.change_speed(-10)
                play_blip(2)

            elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                automaton.change_speed(10)
                play_blip(0)

            elif event.key == pygame.K_BACKSPACE:
                if mouse_y > shared.DISPLAY_HEIGHT - shared.TEXTBOX_HEIGHT:
                    automaton.string = automaton.string[:-1]

                elif hovered_node:
                    automaton.remove_node(hovered_node)
                    automaton.save()
                    play_blip(0)

                else:
                    for arc in arcs.copy():
                        if arc.hovered:
                            if arc.transition_chars:
                                arc.transition_chars.pop()
                                automaton.save()
                                play_blip(4)
                            else:
                                automaton.remove_arc(arc)
                                automaton.save()
                                play_blip(3)
                            break

            elif event.key == pygame.K_SPACE:
                automaton.active = not automaton.active

            elif event.unicode.lower() in "qwertyuiopasdfghjklzxcvbnm":
                if mouse_y > shared.DISPLAY_HEIGHT - shared.TEXTBOX_HEIGHT:
                    automaton.string += event.unicode
                    automaton.status = "inactive"
                    automaton.update()
                    automaton.active = False
                    play_blip(4)

                else:
                    for arc in arcs:
                        if arc.hovered:
                            if event.unicode not in arc.transition_chars:
                                arc.transition_chars.append(event.unicode)
                                automaton.save()
                                play_blip(4)
                            break

        if event.type == pygame.MOUSEBUTTONDOWN and not help_visible:
            if mouse_y > shared.DISPLAY_HEIGHT - shared.TEXTBOX_HEIGHT:
                continue

            if event.button == 1:
                if hovered_node:
                    moving = True
                    selected_node = hovered_node
                    offset = [hovered_node.x - mouse_x, hovered_node.y - mouse_y]
                else:
                    automaton.add_node(Node(mouse_x, mouse_y))
                    play_blip(2)

            elif event.button == 2:
                if hovered_node:
                    hovered_node.is_final = not hovered_node.is_final

            if event.button == 3 and hovered_node:
                connecting = True
                node_from = hovered_node

        if event.type == pygame.MOUSEBUTTONUP and not help_visible:
            if event.button == 1:
                moving = False
                selected_node = None
                offset = [0, 0]

            elif event.button == 3:
                if hovered_node and connecting:
                    connecting = False
                    node_to = hovered_node

                    if not any(arc.node_to is node_to for arc in node_from.outbound_arcs):
                        automaton.add_arc(Arc(node_from, node_to))
                        play_blip(1)

                node_from = None
                node_to = None
                connecting = False

    if not help_visible:
        automaton.update()

    for arc in arcs:
        arc.update()

    if moving:
        selected_node.x = mouse_x + offset[0]
        selected_node.y = mouse_y + offset[1]

    hovered_node = None
    for node in nodes:
        if (node.x - mouse_x) ** 2 + (node.y - mouse_y) ** 2 <= node.radius ** 2:
            node.hovered = True
            hovered_node = node
        else:
            node.hovered = False

    for arc in arcs:
        arc.hovered = dist((mouse_x, mouse_y), arc.get_label_position()) <= 50


    # drawing ---------------------------------------------------------------------------------------------------------------------

    text(display, (20, 20), "Press F1 for help", 20, medium_color, anti_aliased=True)

    automaton.draw(display)

    for arc in arcs:
        arc.draw(display)

    for node in nodes:
        node.draw(display)

    pygame.draw.rect(display, background_color, ((0, shared.DISPLAY_HEIGHT - shared.TEXTBOX_HEIGHT), (shared.DISPLAY_WIDTH, shared.TEXTBOX_HEIGHT)))
    pygame.draw.rect(display, light_color if mouse_y > shared.DISPLAY_HEIGHT - shared.TEXTBOX_HEIGHT else medium_color, ((0, shared.DISPLAY_HEIGHT - shared.TEXTBOX_HEIGHT), (shared.DISPLAY_WIDTH, shared.TEXTBOX_HEIGHT)), 5, 10)

    if not automaton.string:
        text(
            display,
            (shared.DISPLAY_WIDTH / 2, shared.DISPLAY_HEIGHT - shared.TEXTBOX_HEIGHT / 2),
            "Hover here to type in the string loaded onto the automaton's memory",
            30,
            medium_color,
            anti_aliased=True,
            is_centered=True,
        )

    automaton.draw_string(display)

    if help_visible:
        draw_help_menu(display)

    pygame.display.update()
    display.fill(background_color)
    clock.tick_busy_loop(FPS)
