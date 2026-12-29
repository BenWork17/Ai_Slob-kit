from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UL,
    Arrow,
    FadeIn,
    LaggedStart,
    Line,
    RoundedRectangle,
    Scene,
    Text,
    Transform,
    VGroup,
    Write,
)


BACKGROUND = "#12252A"
SURFACE = "#1E373D"
ACTIVE = "#234F49"
BORDER = "#48636A"
TEXT = "#F5F2E8"
MUTED = "#B8CBCA"
MINT = "#A9EDC6"

STEPS = (
    ("01", "Yêu cầu", "Chốt người xem và mục tiêu."),
    ("02", "Cấu trúc", "Ghép nội dung và quan hệ từ nguồn."),
    ("03", "Kiểm chứng", "Rà số liệu, nhãn và đường nối."),
    ("04", "Xuất bản", "Mở HTML để kiểm tra lần cuối."),
)


def label(text, size, color=TEXT, weight="NORMAL"):
    return Text(text, font="Arial", font_size=size, color=color, weight=weight)


class PipelineScene(Scene):
    def construct(self):
        self.camera.background_color = BACKGROUND

        title = label("Từ yêu cầu đến slide", 58, weight="BOLD").to_corner(UL, buff=0.66)
        subtitle = label("Quy trình kiểm tra trước khi xuất HTML", 25, MUTED)
        subtitle.next_to(title, DOWN, aligned_edge=LEFT, buff=0.19)
        divider = Line([-6.4, 1.58, 0], [6.4, 1.58, 0], color=BORDER, stroke_width=1)
        self.play(FadeIn(title, shift=DOWN * 0.11), FadeIn(subtitle), Write(divider), run_time=0.85)

        cards = VGroup()
        boxes = []
        for (number, name, _), x in zip(STEPS, (-4.8, -1.6, 1.6, 4.8)):
            box = RoundedRectangle(width=2.73, height=1.55, corner_radius=0.16)
            box.set_fill(SURFACE, opacity=1).set_stroke(BORDER, width=1.8)
            contents = VGroup(label(number, 25, MINT, "BOLD"), label(name, 31, TEXT, "BOLD"))
            contents.arrange(DOWN, buff=0.14).move_to(box)
            cards.add(VGroup(box, contents).move_to([x, 0.03, 0]))
            boxes.append(box)

        arrows = VGroup(*[
            Arrow(left.get_right(), right.get_left(), buff=0.04, color=MINT, stroke_width=2.4)
            for left, right in zip(cards[:-1], cards[1:])
        ])
        self.play(LaggedStart(*[FadeIn(card) for card in cards], lag_ratio=0.15), FadeIn(arrows), run_time=1.05)

        status = label(STEPS[0][2], 32, MINT, "BOLD").move_to([0, -1.77, 0])
        self.play(FadeIn(status), boxes[0].animate.set_fill(ACTIVE).set_stroke(MINT, width=2.6), run_time=0.4)
        for index, (_, _, detail) in enumerate(STEPS[1:], start=1):
            self.wait(0.88)
            update = label(detail, 32, MINT, "BOLD").move_to(status)
            self.play(
                boxes[index - 1].animate.set_fill(SURFACE).set_stroke(BORDER, width=1.8),
                boxes[index].animate.set_fill(ACTIVE).set_stroke(MINT, width=2.6),
                Transform(status, update),
                run_time=0.44,
            )

        self.wait(1.35)
