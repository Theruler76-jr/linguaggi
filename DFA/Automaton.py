import pygame
import random
from math import sin, cos, atan2, dist, pi

import shared

from helpers import get_bezier, text, play_blip, loaded
from palette import (
    active_color,
    background_color,
    blocked_color,
    light_color,
    medium_color,
    accepted_color,
)

nodes = []
arcs = []
automatons = []


class Node:

    def __init__(self, x, y, name=None, *, is_root=False):
        self.x = x
        self.y = y
        self.radius = 30
        self.color = [200] * 3
        self.hovered = False

        self.is_root = is_root
        self.is_final = False

        self.outbound_arcs = []
        self.inbound_arcs = []

        self.name = name if name else f"q{len(nodes)}"

        nodes.append(self)

    def draw(self, surface):
        pygame.draw.aacircle(surface, self.color, (self.x, self.y), self.radius)

        if self.hovered:
            pygame.draw.aacircle(surface, medium_color, (self.x, self.y), self.radius + 5, 2)

        if self.is_final:
            pygame.draw.aacircle(surface, light_color, (self.x, self.y), self.radius + 5, 2)

        text(surface, (self.x, self.y), self.name, 20, background_color, anti_aliased=True, is_centered=True)

    def destroy(self):
        nodes.remove(self)


class Arc:

    def __init__(self, node_from, node_to, transition_chars=None):
        self.node_from = node_from
        self.node_to = node_to

        self.transition_chars = transition_chars if transition_chars else []

        self.color = medium_color
        self.hovered = False

        self.rest_length = node_from.radius + node_to.radius + 200
        self.fractional_movement = 10
        self.loop_direction = random.uniform(0, 2 * pi) if node_from is node_to else 0

        node_from.outbound_arcs.append(self)
        node_to.inbound_arcs.append(self)

        arcs.append(self)

    def get_label_position(self):
        if self.node_from is self.node_to:
            return (
                self.node_from.x + cos(self.loop_direction) * self.node_from.radius * 3.35,
                self.node_from.y + sin(self.loop_direction) * self.node_from.radius * 3.35,
            )

        return (
            (self.node_from.x + self.node_to.x) / 2,
            (self.node_from.y + self.node_to.y) / 2,
        )

    def update(self):
        dx = self.node_to.x - self.node_from.x
        dy = self.node_to.y - self.node_from.y
        distance = (dx ** 2 + dy ** 2) ** 0.5
        elongation = distance - self.rest_length

        if distance == 0:
            return

        movement = elongation * self.fractional_movement / 200
        dx = dx / distance * movement
        dy = dy / distance * movement

        self.node_from.x += dx
        self.node_from.y += dy
        self.node_to.x -= dx
        self.node_to.y -= dy

    def draw(self, surface):
        self.color = light_color if self.node_from.color == active_color or self.hovered else medium_color

        if self.node_from is self.node_to:
            center = self.node_from.x, self.node_from.y
            radius = self.node_from.radius
            control_points = [
                (
                    center[0] + cos(self.loop_direction - pi / 6) * radius * 4,
                    center[1] + sin(self.loop_direction - pi / 6) * radius * 4,
                ),
                (
                    center[0] + cos(self.loop_direction + pi / 6) * radius * 4,
                    center[1] + sin(self.loop_direction + pi / 6) * radius * 4,
                ),
            ]
            curve = get_bezier(center, center, control_points)
            start_index = next(
                index for index, point in enumerate(curve)
                if dist(point, center) > radius + 10
            )
            end_index = next(
                index for index in range(len(curve) - 1, -1, -1)
                if dist(curve[index], center) > radius + 10
            )
            curve = curve[start_index:end_index + 1]

            pygame.draw.lines(
                surface,
                self.color,
                False,
                [(round(x), round(y)) for x, y in curve],
                5,
            )

            arrow_index = next(
                (
                    index for index in range(len(curve) - 1, 0, -1)
                    if dist(curve[index], center) > radius + 7
                ),
                None,
            )
            if arrow_index is not None:
                tip = curve[arrow_index]
                previous = curve[arrow_index - 1]
                backward_angle = atan2(previous[1] - tip[1], previous[0] - tip[0])
                arrow_length = 10
                for offset in (-pi / 3, pi / 3):
                    arrow_point = (
                        round(tip[0] + cos(backward_angle + offset) * arrow_length),
                        round(tip[1] + sin(backward_angle + offset) * arrow_length),
                    )
                    pygame.draw.line(
                        surface,
                        self.color,
                        (round(tip[0]), round(tip[1])),
                        arrow_point,
                        5,
                    )

            text(surface, self.get_label_position(), ", ".join(self.transition_chars), 40, self.color, anti_aliased=True, is_centered=True, highlight=background_color)
            return

        angle = atan2((self.node_from.y - self.node_to.y), (self.node_from.x - self.node_to.x))
        distance = dist((self.node_from.x, self.node_from.y), (self.node_to.x, self.node_to.y))

        center = (self.node_from.x + self.node_to.x) / 2, (self.node_from.y + self.node_to.y) / 2
        spacing = 10

        start = center[0] + cos(angle) * (distance / 2 - self.node_from.radius - spacing), center[1] + sin(angle) * (distance / 2 - self.node_from.radius - spacing)
        end = center[0] + cos(angle - pi) * (distance / 2 - self.node_to.radius - spacing), center[1] + sin(angle - pi) * (distance / 2 - self.node_to.radius - spacing)
        arrow_point_len = 10

        pygame.draw.aaline(surface, self.color, start, end, 5)
        pygame.draw.aaline(surface, self.color, end, (end[0] + cos(angle + pi * .33) * arrow_point_len, end[1] + sin(angle + pi * .33) * arrow_point_len), 5)
        pygame.draw.aaline(surface, self.color, end, (end[0] + cos(angle - pi * .33) * arrow_point_len, end[1] + sin(angle - pi * .33) * arrow_point_len), 5)

        text(surface, center, ", ".join(self.transition_chars), 40, self.color, anti_aliased=True, is_centered=True, highlight=background_color)

    def destroy(self):
        arcs.remove(self)
        self.node_from.outbound_arcs.remove(self)
        self.node_to.inbound_arcs.remove(self)


class Automaton:

    def __init__(self):
        self.nodes = []
        self.arcs = []

        self.start_node = Node(
            shared.DISPLAY_WIDTH / 2,
            shared.DISPLAY_HEIGHT / 2,
            "S",
            is_root=True,
        )
        self.start_node.color = active_color

        self.nodes.append(self.start_node)
        self.current_node = self.start_node

        self.active = False
        self.status = "inactive"

        self.next_action_cooldown = 30
        self.cooldown_counter = self.next_action_cooldown

        self.string = ""
        self.string_index = 0

        automatons.append(self)
        self.load()

    def save(self):
        raw = ""

        for arc in self.arcs:
            raw += f"{arc.node_from.name} {int(arc.node_from.x)} {int(arc.node_from.y)} {arc.node_to.name} {int(arc.node_to.x)} {int(arc.node_to.y)} {" ".join(arc.transition_chars)}\n"

        with open(shared.WORKING_DIR / "save.dfa", "w") as file:
            file.write(raw)


    def load(self):
        with open(shared.WORKING_DIR / "save.dfa", "a+") as file:
            file.seek(0)
            raw = file.read()

        if not raw: return

        node_dict = {}
        
        for line in raw.split("\n"):

            if not line: continue

            arc_string = [substring for substring in line.split(" ") if substring]

            if arc_string[0] not in node_dict:
                node_dict[arc_string[0]] = Node(float(arc_string[1]), float(arc_string[2]), name=arc_string[0], is_root=arc_string[0] == 'S')
                if arc_string[0] == 'S':
                    self.nodes.remove(self.start_node)
                    nodes.remove(self.start_node)
                    self.start_node = node_dict[arc_string[0]]
                    self.start_node.color = active_color
                self.add_node(node_dict[arc_string[0]], should_save=False)

            if arc_string[3] not in node_dict:
                node_dict[arc_string[3]] = Node(float(arc_string[4]), float(arc_string[5]), name=arc_string[3], is_root=arc_string[3] == 'S')
                if arc_string[3] == 'S':
                    self.nodes.remove(self.start_node)
                    nodes.remove(self.start_node)
                    self.start_node = node_dict[arc_string[3]]
                    self.start_node.color = active_color
                self.add_node(node_dict[arc_string[3]], should_save=False)

            self.add_arc(Arc(node_dict[arc_string[0]], node_dict[arc_string[3]], arc_string[6:]), should_save=False)


    def add_node(self, node, should_save=True):
        self.nodes.append(node)

        if should_save:
            self.save()

    def add_arc(self, arc, should_save=True):
        self.arcs.append(arc)

        if should_save:
            self.save()

    def remove_node(self, node):
        if node.is_root:
            return
        
        for arc in node.outbound_arcs.copy():
            self.remove_arc(arc)

        for arc in node.inbound_arcs.copy():
            self.remove_arc(arc)

        self.nodes.remove(node)
        node.destroy()
        self.save()

    def remove_arc(self, arc):
        self.arcs.remove(arc)
        arc.destroy()
        self.save()


    def change_speed(self, amount):
        self.next_action_cooldown = max(10, min(100, self.next_action_cooldown + amount))
        self.cooldown_counter = min(self.cooldown_counter, self.next_action_cooldown)

    def update(self):
        if not self.active or len(self.string) == 0:
            return

        if self.status in ["blocked", "accepted"]:
            self.status = "inactive"

        if self.status == "inactive":
            self.status = "working"
            self.current_node.color = medium_color
            self.current_node = self.start_node
            self.string_index = 0
            self.start_node.color = active_color

        if self.cooldown_counter == 0:

            play_blip(0)
            self.cooldown_counter = self.next_action_cooldown

            for arc in self.current_node.outbound_arcs:
                if self.string[self.string_index] in arc.transition_chars:
                    self.current_node.color = light_color
                    self.current_node = arc.node_to
                    self.current_node.color = active_color
                    self.string_index += 1

                    if self.string_index == len(self.string):
                        if self.current_node.is_final:
                            self.active = False
                            self.status = "accepted"
                            self.current_node.color = accepted_color
                        else:
                            self.active = False
                            self.status = "blocked"
                            self.current_node.color = blocked_color

                    break
            else:
                self.active = False
                self.status = "blocked"
                self.current_node.color = blocked_color
        else:
            self.cooldown_counter -= 1

    def draw(self, display):
        min_x = max_x = self.nodes[0].x
        min_y = max_y = self.nodes[0].y

        for node in self.nodes:
            min_x = min(min_x, node.x)
            max_x = max(max_x, node.x)
            min_y = min(min_y, node.y)
            max_y = max(max_y, node.y)

        color = medium_color
        match self.status:
            case "inactive":
                color = medium_color
            case "working":
                color = active_color if self.active else light_color
            case "blocked":
                color = blocked_color
            case "accepted":
                color = accepted_color

        padding = 100
        pygame.draw.rect(display, color, (
            (min_x - padding, min_y - padding),
            (max_x - min_x + padding * 2, max_y - min_y + padding * 2)
        ), 5, 10)

        status_message = f"Automaton - {self.status}"
        text(display, (min_x - padding, min_y - padding - 35), status_message, 20, color, anti_aliased=True)


    def draw_string(self, display):
        if self.string:
            font = loaded[35]
            letter_widths = [font.size(letter)[0] for letter in self.string]
            letter_spacing = 4
            string_width = sum(letter_widths) + letter_spacing * (len(self.string) - 1)
            letter_x = (display.get_width() - string_width) / 2
            string_y = display.get_height() - shared.TEXTBOX_HEIGHT / 2

            for index, (letter, letter_width) in enumerate(zip(self.string, letter_widths)):
                letter_color = light_color
                if index < self.string_index:
                    letter_color = accepted_color
                elif self.status == "working" and index == self.string_index:
                    letter_color = active_color
                elif self.status == "blocked" and index == self.string_index:
                    letter_color = blocked_color

                text(
                    display,
                    (letter_x + letter_width / 2, string_y),
                    letter,
                    35,
                    letter_color,
                    anti_aliased=True,
                    is_centered=True,
                )
                letter_x += letter_width + letter_spacing
