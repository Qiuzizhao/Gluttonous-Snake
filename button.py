import pygame.font


class Button:

    def __init__(self, gs_game, msg):
        '''初始化按钮的属性'''
        self.screen = gs_game.screen
        self.screen_rect = gs_game.screen.get_rect()
        self.settings = gs_game.settings

        # 设置按钮的尺寸和其他属性
        self.width = self.settings.button_width
        self.height = self.settings.button_height
        self.button_color = self.settings.button_color
        self.text_color = self.settings.button_text_color
        self.font = self.settings.button_font

        #创建按钮的 rect 对象，并调整位置（放在底部以便给排行榜留出空间）
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        self.rect.centerx = self.screen_rect.centerx
        self.rect.bottom = self.screen_rect.bottom - 50

        #按钮的标签只需创建一次
        self._prep_msg(msg)

    def _prep_msg(self, msg):
        '''将 msg 渲染为图像，并使其在按钮上居中'''
        self.msg_image = self.font.render(msg, True, self.text_color,
                                          self.button_color)
        self.msg_image_rect = self.msg_image.get_rect()
        self.msg_image_rect.center = self.rect.center

    def draw_button(self):
        #绘制一个用颜色填充的按钮，在绘制文本
        self.screen.fill(self.button_color, self.rect)
        self.screen.blit(self.msg_image, self.msg_image_rect)
