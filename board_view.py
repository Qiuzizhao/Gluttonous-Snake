import pygame


def draw_board(game, screen=None):
    if screen is None:
        screen = game.screen
    settings = game.settings
    width, height = screen.get_size()
    columns = [round(col * width / settings.COL) for col in range(settings.COL + 1)]
    rows = [round(row * height / settings.ROW) for row in range(settings.ROW + 1)]

    screen.fill(settings.board_color_a)
    for row, (top, bottom) in enumerate(zip(rows, rows[1:])):
        for col, (left, right) in enumerate(zip(columns, columns[1:])):
            if (row + col) % 2:
                pygame.draw.rect(screen, settings.board_color_b, (left, top, right - left, bottom - top))

    line_width = max(1, round(width / settings.screen_width))
    for x in columns[1:-1]:
        pygame.draw.line(screen, settings.grid_line_color, (x, 0), (x, height), line_width)
    for y in rows[1:-1]:
        pygame.draw.line(screen, settings.grid_line_color, (0, y), (width, y), line_width)

    pygame.draw.rect(screen, settings.board_border_color, screen.get_rect(), line_width * 2)
    game.snake.draw_snake(screen)
    for food in game.granary:
        food.draw_food(screen)
