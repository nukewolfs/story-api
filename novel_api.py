#!/usr/bin/env python3
"""
小说API服务
功能: 提供小说生成/章节管理/用户订阅API
"""
import os
import json
import time
import random
import hashlib
from flask import Flask, request, jsonify
from datetime import datetime
from typing import Dict, List, Optional

app = Flask(__name__)

# ==================== 数据存储 ====================
class NovelStore:
    def __init__(self):
        self.novels = {}  # novel_id -> novel_data
        self.users = {}   # user_id -> user_data
        self.subscriptions = {}  # user_id -> [novel_ids]
        self.chapters = {}  # (novel_id, chapter_num) -> content
    
    def create_novel(self, title: str, genre: str, author: str) -> str:
        novel_id = hashlib.md5(f"{title}{time.time()}".encode()).hexdigest()[:12]
        
        self.novels[novel_id] = {
            'id': novel_id,
            'title': title,
            'genre': genre,
            'author': author,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'chapters': 0,
            'views': 0,
            'likes': 0,
            'status': '连载中'
        }
        
        return novel_id
    
    def add_chapter(self, novel_id: str, title: str, content: str) -> bool:
        if novel_id not in self.novels:
            return False
        
        novel = self.novels[novel_id]
        chapter_num = novel['chapters'] + 1
        
        self.chapters[(novel_id, chapter_num)] = {
            'title': title,
            'content': content,
            'word_count': len(content),
            'created_at': datetime.now().isoformat()
        }
        
        novel['chapters'] = chapter_num
        novel['updated_at'] = datetime.now().isoformat()
        
        return True
    
    def get_chapter(self, novel_id: str, chapter_num: int) -> Optional[Dict]:
        key = (novel_id, chapter_num)
        if key not in self.chapters:
            return None
        
        chapter = self.chapters[key].copy()
        chapter['chapter_num'] = chapter_num
        
        # 增加浏览量
        if novel_id in self.novels:
            self.novels[novel_id]['views'] += 1
        
        return chapter
    
    def list_novels(self, genre: str = None, page: int = 1, size: int = 10) -> List[Dict]:
        novels = list(self.novels.values())
        
        if genre:
            novels = [n for n in novels if n['genre'] == genre]
        
        # 按更新时间排序
        novels.sort(key=lambda x: x['updated_at'], reverse=True)
        
        # 分页
        start = (page - 1) * size
        end = start + size
        
        return novels[start:end]
    
    def register_user(self, username: str, email: str) -> str:
        user_id = hashlib.md5(f"{username}{time.time()}".encode()).hexdigest()[:12]
        
        self.users[user_id] = {
            'id': user_id,
            'username': username,
            'email': email,
            'created_at': datetime.now().isoformat(),
            'role': 'reader'
        }
        
        self.subscriptions[user_id] = []
        
        return user_id
    
    def subscribe(self, user_id: str, novel_id: str) -> bool:
        if user_id not in self.subscriptions:
            return False
        if novel_id not in self.novels:
            return False
        
        if novel_id not in self.subscriptions[user_id]:
            self.subscriptions[user_id].append(novel_id)
        
        return True

store = NovelStore()

# ==================== 小说生成器 ====================
class AIGenerator:
    """AI小说生成（模板版）"""
    
    TEMPLATES = {
        '都市': {
            'starts': [
                '繁华的CBD写字楼灯火通明，',
                '老北京胡同里传来阵阵笑声，',
                '上海陆家嘴的夜景格外迷人，'
            ],
            'conflicts': [
                '职场斗争让他疲惫不堪',
                '一个神秘电话打破了平静的生活',
                '继承之争悄然展开'
            ],
            'endings': [
                '最终，他/她凭借自己的努力获得了成功',
                '真相大白，一切尘埃落定',
                '新的故事即将开始'
            ]
        },
        '玄幻': {
            'starts': [
                '灵气复苏，万物觉醒。',
                '古老的洞府中，一道光芒冲天而起。',
                '苍穹之上，雷劫降临。'
            ],
            'conflicts': [
                '为了突破境界，他不得不冒险一搏',
                '神兵利器引发各方争夺',
                '宗门大战一触即发'
            ],
            'endings': [
                '他/她终于证道成仙',
                '诸天万界为之震动',
                '传奇还在继续'
            ]
        },
        '悬疑': {
            'starts': [
                '凌晨三点，电话铃声刺耳地响起。',
                '古宅的大门缓缓打开，',
                '密室中的血迹触目惊心。'
            ],
            'conflicts': [
                '连环杀人案背后的真相是什么？',
                '每个人都有不在场证明，但又都有嫌疑',
                '证据指向了一个不可能的人'
            ],
            'endings': [
                '真相大白，凶手竟然是...',
                '案件告破，但新的谜团又出现',
                '开放式结局留给读者想象'
            ]
        }
    }
    
    def generate_chapter(self, genre: str, chapter_num: int) -> Dict:
        if genre not in self.TEMPLATES:
            genre = random.choice(list(self.TEMPLATES.keys()))
        
        template = self.TEMPLATES[genre]
        
        start = random.choice(template['starts'])
        conflict = random.choice(template['conflicts'])
        ending = random.choice(template['endings'])
        
        content = f"""
第{chapter_num}章

{start}

{conflict}。

就在这关键时刻，命运齿轮开始转动。

{ending}。

（未完待续）
"""
        
        return {
            'title': f'第{chapter_num}章',
            'content': content,
            'word_count': len(content)
        }
    
    def generate_novel(self, genre: str, title: str, chapters: int = 20) -> str:
        novel_id = store.create_novel(title, genre, 'AI Writer')
        
        for i in range(1, chapters + 1):
            chapter = self.generate_chapter(genre, i)
            store.add_chapter(novel_id, chapter['title'], chapter['content'])
        
        return novel_id

generator = AIGenerator()

# ==================== API路由 ====================

@app.route('/api/novels', methods=['GET'])
def list_novels():
    """获取小说列表"""
    genre = request.args.get('genre')
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 10))
    
    novels = store.list_novels(genre, page, size)
    
    return jsonify({
        'success': True,
        'data': novels,
        'page': page,
        'size': size
    })

@app.route('/api/novels/<novel_id>', methods=['GET'])
def get_novel(novel_id):
    """获取小说详情"""
    if novel_id not in store.novels:
        return jsonify({'error': '小说不存在'}), 404
    
    novel = store.novels[novel_id].copy()
    return jsonify({'success': True, 'data': novel})

@app.route('/api/novels/<novel_id>/chapters/<int:chapter_num>', methods=['GET'])
def get_chapter(novel_id, chapter_num):
    """获取章节内容"""
    chapter = store.get_chapter(novel_id, chapter_num)
    
    if not chapter:
        return jsonify({'error': '章节不存在'}), 404
    
    return jsonify({'success': True, 'data': chapter})

@app.route('/api/novels/generate', methods=['POST'])
def generate_novel():
    """AI生成小说"""
    data = request.get_json() or {}
    
    genre = data.get('genre', '都市')
    title = data.get('title', f'AI生成小说_{int(time.time())}')
    chapters = data.get('chapters', 20)
    
    novel_id = generator.generate_novel(genre, title, chapters)
    
    novel = store.novels[novel_id]
    
    return jsonify({
        'success': True,
        'data': novel
    })

@app.route('/api/novels/<novel_id>/chapters', methods=['POST'])
def add_chapter(novel_id):
    """添加章节"""
    data = request.get_json() or {}
    
    title = data.get('title', '新章节')
    content = data.get('content', '')
    
    if not content:
        return jsonify({'error': '内容不能为空'}), 400
    
    success = store.add_chapter(novel_id, title, content)
    
    if success:
        return jsonify({'success': True})
    else:
        return jsonify({'error': '小说不存在'}), 404

@app.route('/api/users/register', methods=['POST'])
def register():
    """用户注册"""
    data = request.get_json() or {}
    
    username = data.get('username', '')
    email = data.get('email', '')
    
    if not username:
        return jsonify({'error': '用户名不能为空'}), 400
    
    user_id = store.register_user(username, email)
    
    return jsonify({
        'success': True,
        'user_id': user_id
    })

@app.route('/api/users/<user_id>/subscribe', methods=['POST'])
def subscribe(user_id):
    """订阅小说"""
    data = request.get_json() or {}
    novel_id = data.get('novel_id')
    
    if not novel_id:
        return jsonify({'error': '小说ID不能为空'}), 400
    
    success = store.subscribe(user_id, novel_id)
    
    if success:
        return jsonify({'success': True})
    else:
        return jsonify({'error': '订阅失败'}), 400

@app.route('/health', methods=['GET'])
def health():
    """健康检查"""
    return jsonify({
        'status': 'ok',
        'novels': len(store.novels),
        'users': len(store.users)
    })

# ==================== 启动 ====================
if __name__ == '__main__':
    print("=" * 50)
    print("📖 小说API服务")
    print("=" * 50)
    print("端点:")
    print("  GET  /api/novels           小说列表")
    print("  GET  /api/novels/:id       小说详情")
    print("  GET  /api/novels/:id/chapters/:num  章节内容")
    print("  POST /api/novels/generate  AI生成小说")
    print("  POST /api/users/register    用户注册")
    print("=" * 50)
    
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
