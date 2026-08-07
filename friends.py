import requests
from bs4 import BeautifulSoup
from steam_utils import get_steam_id

def fetch_friends(url_prefix):
    steam_id = get_steam_id()
    if not steam_id:
        return {"error": "等待账号登录"}

    base_url = url_prefix.rstrip("/")
    url = f"{base_url}/profiles/{steam_id}/friends/"
    try:
        resp = requests.get(url, timeout=10)
        resp.encoding = 'utf-8'
        if resp.status_code != 200:
            return {"error": f"HTTP {resp.status_code}"}

        soup = BeautifulSoup(resp.text, 'html.parser')
        if soup.find('div', class_='login_form') or 'login' in resp.url:
            return {"error": "需要登录平台，请先在浏览器登录"}

        friend_blocks = soup.find_all('div', class_='friend_block_v2')
        if not friend_blocks:
            return {"error": "未找到好友列表"}

        friends = []
        for block in friend_blocks:
            classes = block.get('class', [])

            if 'in-game' in classes:
                state = '游戏中'
            elif 'offline' in classes:
                state = '离线'
            else:
                state = '在线'

            content = block.find('div', class_='friend_block_content')
            if not content:
                continue
            name = content.contents[0].strip() if content.contents else '未知'

            game_span = content.find('span', class_='friend_game_link')
            game = game_span.get_text(strip=True) if game_span else ''

            avatar_url = ''
            avatar_div = block.find('div', class_='player_avatar')
            if avatar_div:
                img = avatar_div.find('img')
                if img and img.get('src'):
                    avatar_url = img['src']
                    if avatar_url.startswith('//'):
                        avatar_url = 'https:' + avatar_url
                    elif avatar_url.startswith('/'):
                        avatar_url = base_url + avatar_url

            friends.append({
                'name': name,
                'state': state,
                'game': game,
                'avatar_url': avatar_url
            })
        return friends if friends else {"error": "未解析到好友"}
    except requests.exceptions.ConnectTimeout:
        return {"error": "无法打开Steam网页，请先在浏览器是否能打开Steam"}
    except Exception as e:
        return {"error": f"请求异常: {str(e)}"}
