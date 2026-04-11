import pygame.font

from Gluttonous_Snake import Snake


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

    def check_high_score(self):
        '''检查是否诞生了新的最高得分'''
        if self.stats.score > self.stats.high_score:
            self.stats.high_score = self.stats.score
            self.prep_high_score()

    def prep_score(self):
        '''将得分转换为一副渲染的图像'''

        score_str = "SCORE" + "{:,}".format(self.stats.score)
        self.score_image = self.font.render(score_str, True, self.text_color,
                                            self.settings.bg_color)

        #在屏幕右上角显示得分
        self.score_rect = self.score_image.get_rect()
        self.score_rect.right = self.screen_rect.right - 20
        self.score_rect.top = 20

    def prep_high_score(self):
        '''将最高得分转换为渲染的图像'''

        high_score_str = "HIGHEST" + "{:,}".format(self.stats.high_score)
        self.high_score_image = self.font.render(high_score_str, True,
                                                 self.text_color,
                                                 self.settings.bg_color)

        #将最高得分放在屏幕顶部中央
        self.high_score_rect = self.high_score_image.get_rect()
        self.high_score_rect.centerx = self.screen_rect.centerx
        self.high_score_rect.top = self.score_rect.top

    def show_score(self):
        '''在屏幕上显示得分'''
        self.screen.blit(self.score_image, self.score_rect)
        self.screen.blit(self.high_score_image, self.high_score_rect)
        
    def show_leaderboard(self):
        '''在游戏未开始时显示排行榜'''
        # 绘制半透明背景遮罩
        s = pygame.Surface((self.settings.screen_width, self.settings.screen_height))
        s.set_alpha(128)
        s.fill((255, 255, 255))
        self.screen.blit(s, (0, 0))
        
        # 绘制标题
        title_font = pygame.font.SysFont(None, 64)
        title_image = title_font.render("Leaderboard", True, self.text_color)
        title_rect = title_image.get_rect()
        title_rect.centerx = self.screen_rect.centerx
        title_rect.top = 100
        self.screen.blit(title_image, title_rect)
        
        # 绘制记录
        start_y = 180
        list_font = pygame.font.SysFont(None, 36)
        
        if not self.stats.high_scores:
            empty_msg = list_font.render("No Records Yet", True, self.text_color)
            empty_rect = empty_msg.get_rect()
            empty_rect.centerx = self.screen_rect.centerx
            empty_rect.top = start_y
            self.screen.blit(empty_msg, empty_rect)
            return

        for i, record in enumerate(self.stats.high_scores):
            score = record.get('score', 0)
            time_str = record.get('time', '')
            
            # 渲染名次与分数
            rank_str = f"Top {i+1}: {score} pts"
            rank_img = list_font.render(rank_str, True, self.text_color)
            rank_rect = rank_img.get_rect()
            rank_rect.right = self.screen_rect.centerx - 20
            rank_rect.top = start_y + i * 50
            
            # 渲染时间
            time_img = list_font.render(time_str, True, (100, 100, 100))
            time_rect = time_img.get_rect()
            time_rect.left = self.screen_rect.centerx + 20
            time_rect.top = start_y + i * 50
            
            self.screen.blit(rank_img, rank_rect)
            self.screen.blit(time_img, time_rect)