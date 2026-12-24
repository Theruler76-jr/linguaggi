import pygame
import sys
from math import dist

from Automaton import (
    Arc,
    Automaton,
    Node,
    arcs,
    nodes,
)
from helpers import load_blip_sounds, load_fonts, play_blip, text
from palette import background_color, light_color, medium_color


pygame.display.init()
pygame.mixer.init()
load_blip_sounds()

pygame.font.init()
load_fonts()

display_width = pygame.display.Info().current_w
display_height = pygame.display.Info().current_h

display = pygame.display.set_mode((display_width, display_height))
pygame.display.set_caption("DFA Visualizer")

clock = pygame.time.Clock()
FPS = 60

textbox_height = 100
automaton = Automaton(display_width, display_height)

hovered_node = None
selected_node = None

node_from = None
node_to = None

connecting = False

moving = False
offset = [0, 0]

while True:
    mouse_x, mouse_y = pygame.mouse.get_pos()
    events = pygame.event.get()

    for event in events:
        if event.type == pygame.QUIT:
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                sys.exit()

            elif event.key == pygame.K_BACKSPACE:
                if mouse_y > display_height - textbox_height:
                    automaton.string = automaton.string[:-1]

                elif hovered_node:
                    automaton.remove_node(hovered_node)
                    play_blip(0)

                else:
                    for arc in arcs.copy():
                        if arc.hovered:
                            if arc.transition_chars:
                                arc.transition_chars.pop()
                                play_blip(4)
                            else:
                                arc.destroy()
                                play_blip(3)
                            break

            elif event.key == pygame.K_SPACE:
                automaton.active = not automaton.active

            elif event.unicode.lower() in "qwertyuiopasdfghjklzxcvbnm":
                if mouse_y > display_height - textbox_height:
                    automaton.string += event.unicode
                    play_blip(4)

                else:
                    for arc in arcs:
                        if arc.hovered:
                            if event.unicode not in arc.transition_chars:
                                arc.transition_chars.append(event.unicode)
                                play_blip(4)
                            break

        if event.type == pygame.MOUSEBUTTONDOWN:
            if mouse_y > display_height - textbox_height:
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

        if event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                moving = False
                selected_node = None
                offset = [0, 0]

            elif event.button == 3:
                if hovered_node and connecting:
                    connecting = False
                    node_to = hovered_node

                    if not any(arc.node_to is node_to for arc in node_from.outbound_arcs):
                        Arc(node_from, node_to)
                        play_blip(1)

                node_from = None
                node_to = None
                connecting = False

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

    automaton.draw(display)

    for arc in arcs:
        arc.draw(display)

    for node in nodes:
        node.draw(display)

    pygame.draw.rect(display, background_color, ((0, display_height - textbox_height), (display_width, textbox_height)))
    pygame.draw.rect(display, light_color if mouse_y > display_height - textbox_height else medium_color, ((0, display_height - textbox_height), (display_width, textbox_height)), 5, 10)

    text(
        display,
        (display_width / 2, display_height - textbox_height / 2),
        automaton.string if automaton.string else "Hover to type in the string loaded on the automaton's memory",
        30,
        light_color if automaton.string else medium_color,
        anti_aliased=True,
        is_centered=True,
    )

    pygame.display.update()
    display.fill(background_color)
    clock.tick_busy_loop(FPS)
