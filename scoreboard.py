from functools import cached_property

import pygame


class Scoreboard:
    '''显示得分信息的类'''

    def __init__(self, gs_game):
        '''初始化显示得分涉及的属性'''
        self.gs_game = gs_game
        self.screen = gs_game.screen
        self.screen_rect = gs_game.screen.get_rect()
        self.settings = gs_game.settings
        self.stats = gs_game.stats

        #显示得分信息时使用的字体设置
        self.text_color = self.settings.scoreboard_text_color
        self.font = self.settings.scoreboard_font

        #准备包含最高得分和当前得分的图像
        self.prep_score()
        self.prep_high_score()

    def _render_text(self, text, font, color, shadow_color=(190, 214, 242)):
        """带轻阴影的抗锯齿文本渲染，提升可读性。"""
        txt = font.render(text, True, color)
        shadow = font.render(text, True, shadow_color)
        surf = pygame.Surface((txt.get_width() + 2, txt.get_height() + 2), pygame.SRCALPHA)
        surf.blit(shadow, (1, 1))
        surf.blit(txt, (0, 0))
        return surf

    def check_high_score(self):
        '''检查是否诞生了新的最高得分'''
        if self.stats.score > self.stats.high_score:
            self.stats.high_score = self.stats.score
            self.prep_high_score()

    def prep_score(self):
        '''将得分转换为一副渲染的图像'''

        score_str = "SCORE " + "{:,}".format(self.stats.score)
        self.score_image = self._render_text(score_str, self.font, self.text_color)

        #在屏幕右上角显示得分
        self.score_rect = self.score_image.get_rect()
        self.score_rect.right = self.screen_rect.right - 20
        self.score_rect.top = 16
        self._resolve_top_label_overlap()

    def prep_high_score(self):
        '''将最高得分转换为渲染的图像'''

        high_score_str = "BEST " + "{:,}".format(self.stats.high_score)
        self.high_score_image = self._render_text(high_score_str, self.font, self.text_color)

        # 将最高得分放在屏幕左上角，避免挡住中间视野
        self.high_score_rect = self.high_score_image.get_rect()
        self.high_score_rect.left = 20
        self.high_score_rect.top = 16
        self._resolve_top_label_overlap()

    def _resolve_top_label_overlap(self):
        """避免 HIGHEST 与 SCORE 在窄屏或高分位数下互相遮挡。"""
        if hasattr(self, "score_rect") and hasattr(self, "high_score_rect"):
            if self.high_score_rect.colliderect(self.score_rect):
                self.score_rect.top = self.high_score_rect.bottom + 6

    def show_score(self):
        '''在屏幕上显示得分'''
        self.screen.blit(self.score_image, self.score_rect)
        self.screen.blit(self.high_score_image, self.high_score_rect)
        
    @cached_property
    def leaderboard_fonts(self):
        return (
            self.settings.load_ui_font(34, bold=True),
            self.settings.load_ui_font(26, bold=True),
            self.settings.load_ui_font(19),
        )

    def show_leaderboard(self, title="Leaderboard"):
        '''在游戏未开始时显示排行榜'''
        # 亮色主题：使用浅色柔和遮罩
        overlay = pygame.Surface((self.settings.screen_width, self.settings.screen_height), pygame.SRCALPHA)
        overlay.fill((255, 255, 255, 96))
        self.screen.blit(overlay, (0, 0))

        # 绘制排行榜面板
        panel_margin = 54
        panel_rect = pygame.Rect(
            panel_margin,
            72,
            self.settings.screen_width - panel_margin * 2,
            self.settings.screen_height - 168,
        )
        pygame.draw.rect(self.screen, (250, 253, 255), panel_rect, border_radius=12)
        pygame.draw.rect(self.screen, (156, 192, 236), panel_rect, 2, border_radius=12)
        
        # 绘制标题
        title_font, score_font, time_font = self.leaderboard_fonts
        title_image = self._render_text(title, title_font, (22, 56, 98))
        title_rect = title_image.get_rect()
        title_rect.centerx = panel_rect.centerx
        title_rect.top = panel_rect.top + 16
        self.screen.blit(title_image, title_rect)
        
        # 绘制记录
        start_y = title_rect.bottom + 10
        
        if not self.stats.high_scores:
            empty_msg = self._render_text("No Records Yet", score_font, (50, 86, 128))
            empty_rect = empty_msg.get_rect()
            empty_rect.centerx = panel_rect.centerx
            empty_rect.top = start_y
            self.screen.blit(empty_msg, empty_rect)
            return

        for i, record in enumerate(self.stats.high_scores):
            score = record.get('score', 0)
            time_str = record.get('time', '')
            mode = str(record.get('mode', 'HUMAN')).upper()
            if mode not in ('AI', 'HUMAN'):
                mode = 'HUMAN'

            row_top = start_y + i * 48
            row_rect = pygame.Rect(panel_rect.left + 12, row_top, panel_rect.width - 24, 42)
            pygame.draw.rect(self.screen, (238, 247, 255), row_rect, border_radius=8)

            rank_str = f"[{mode}] Top {i + 1}: {score} pts"
            rank_img = self._render_text(rank_str, score_font, (24, 58, 98))
            rank_rect = rank_img.get_rect()
            rank_rect.left = row_rect.left + 12
            rank_rect.top = row_rect.top + 3

            time_img = self._render_text(time_str, time_font, (88, 118, 156), shadow_color=(205, 224, 246))
            time_rect = time_img.get_rect()
            time_rect.left = row_rect.left + 12
            time_rect.top = rank_rect.bottom - 2

            self.screen.blit(rank_img, rank_rect)
            self.screen.blit(time_img, time_rect)
