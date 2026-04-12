import json
from datetime import datetime
import os

class GameStats:
    '''跟踪游戏的统计信息'''
    
    def __init__(self, gs_game):
        '''初始化统计信息'''
        self.settings = gs_game.settings
        self.reset_stats()
        
        #游戏刚启动时处于非活动状态
        self.game_active = False
        
        #加载历史成绩
        self.scores_file = 'high_scores.json'
        self.high_scores = self.load_high_scores()
        #为了兼容原来的最高分逻辑
        self.high_score = self.high_scores[0]['score'] if self.high_scores else 0
        
    def load_high_scores(self):
        '''从本地加载排行榜数据'''
        if os.path.exists(self.scores_file):
            try:
                with open(self.scores_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return []
        
    def save_score(self, mode='HUMAN'):
        '''游戏结束时保存成绩'''
        time_str = datetime.now().strftime('%Y-%m-%d %H:%M')
        self.high_scores.append({'score': self.score, 'time': time_str, 'mode': mode})
        # 按分数降序排列，保留前5名
        self.high_scores.sort(key=lambda x: x['score'], reverse=True)
        self.high_scores = self.high_scores[:5]
        
        # 更新最高分
        if self.high_scores:
            self.high_score = self.high_scores[0]['score']
            
        # 写入文件
        with open(self.scores_file, 'w', encoding='utf-8') as f:
            json.dump(self.high_scores, f, ensure_ascii=False, indent=4)
        
    def reset_stats(self):
        '''初始化在游戏运行期间可能变化的统计信息'''
        self.score = 0
