"""
Dungeons and Dice - Windows Version
A D&D-style dungeon crawler RPG with character classes and progression
Cross-platform (Windows, Mac, Linux)
"""

from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

# RPG constants
GRID_SIZE = 40
TILE_SIZE = 2
classes = {'fighter': {'hp':120,'dmg':25,'spd':8}, 'rogue': {'hp':90,'dmg':20,'spd':11}, 'wizard': {'hp':70,'dmg':35,'spd':7}}
selected_class = 'fighter'

class GameState:
    def __init__(self):
        stats = classes[selected_class]
        self.hp, self.max_hp, self.damage, self.speed = stats['hp'], stats['hp'], stats['dmg'], stats['spd']
        self.level, self.xp, self.floor, self.kills, self.gold = 1, 0, 1, 0, 0
        self.attack_timer = 0

game_state = GameState()

def generate_dungeon():
    grid = [[0]*GRID_SIZE for _ in range(GRID_SIZE)]
    rooms = []
    for _ in range(70):
        if len(rooms) >= 10: break
        w,h = random.randint(6,10), random.randint(6,10)
        x,y = random.randint(3,GRID_SIZE-w-3), random.randint(3,GRID_SIZE-h-3)
        if not any(not (x+w+2<r['x'] or x>r['x']+r['w']+2 or y+h+2<r['y'] or y>r['y']+r['h']+2) for r in rooms):
            for ry in range(y,y+h):
                for rx in range(x,x+w):
                    grid[ry][rx] = 1
            rooms.append({'x':x,'y':y,'w':w,'h':h})

    for i in range(len(rooms)-1):
        r1,r2 = rooms[i],rooms[i+1]
        cx,cy,tx,ty = r1['x']+r1['w']//2,r1['y']+r1['h']//2,r2['x']+r2['w']//2,r2['y']+r2['h']//2
        while cx!=tx: grid[cy][cx]=1; cx+=1 if cx<tx else -1
        while cy!=ty: grid[cy][cx]=1; cy+=1 if cy<ty else -1
    return grid,rooms

def build_dungeon(grid):
    root = Entity()
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            if grid[y][x]:
                Entity(model='cube',color=color.rgb((x+y)%2*10+40,35,30),position=(x*TILE_SIZE,0,y*TILE_SIZE),scale=(TILE_SIZE,0.1,TILE_SIZE),collider='box',parent=root)
                for dx,dz in [(-1,0),(1,0),(0,-1),(0,1)]:
                    if 0<=x+dx<GRID_SIZE and 0<=y+dz<GRID_SIZE and not grid[y+dz][x+dx]:
                        Entity(model='cube',color=color.rgb(65,55,50),position=(x*TILE_SIZE+dx*TILE_SIZE/2,2.5,y*TILE_SIZE+dz*TILE_SIZE/2),scale=(TILE_SIZE if dx==0 else 0.3,5,TILE_SIZE if dz==0 else 0.3),collider='box',parent=root)
    return root

class Monster(Entity):
    def __init__(self,pos,mtype=0):
        types=[{'name':'Goblin','hp':25,'dmg':8,'spd':3,'xp':15,'gold':5,'col':color.rgb(100,140,80)},
               {'name':'Orc','hp':45,'dmg':15,'spd':2,'xp':35,'gold':12,'col':color.rgb(90,110,70)},
               {'name':'Troll','hp':80,'dmg':25,'spd':1.5,'xp':60,'gold':25,'col':color.rgb(70,90,60)}]
        m=types[min(mtype,2)]
        super().__init__(model='cube',color=m['col'],position=pos,scale=(0.9,2,0.9),collider='box')
        self.max_hp,self.hp,self.damage,self.speed,self.xp_reward,self.gold_reward,self.attack_timer=m['hp'],m['hp'],m['dmg'],m['spd'],m['xp'],m['gold'],0
        monsters.append(self)

    def update(self):
        if not hasattr(player,'position'): return
        dir=player.position-self.position; dir.y=0
        if dir.length()>1.8: self.position+=dir.normalized()*self.speed*time.dt
        else:
            self.attack_timer-=time.dt
            if self.attack_timer<=0:
                game_state.hp-=self.damage
                update_ui()
                self.attack_timer=1.2

grid,rooms=generate_dungeon()
dungeon=build_dungeon(grid)
monsters=[]

start=rooms[0]
player=FirstPersonController(position=Vec3((start['x']+start['w']//2)*TILE_SIZE,1,(start['y']+start['h']//2)*TILE_SIZE),speed=game_state.speed)
player.cursor.visible=False
player.gravity=0

for room in rooms[3:]:
    for _ in range(random.randint(1,3)):
        mx,mz=(room['x']+random.randint(1,room['w']-1))*TILE_SIZE,(room['y']+random.randint(1,room['h']-1))*TILE_SIZE
        Monster(Vec3(mx,1,mz),min(game_state.floor-1,2))

hp_text=Text(text=f'HP: {game_state.hp}/{game_state.max_hp}',position=(-0.85,0.45),scale=2,color=color.red)
level_text=Text(text=f'Level {game_state.level} ({selected_class.title()})',position=(-0.85,0.40),scale=2,color=color.cyan)
xp_text=Text(text=f'XP: {game_state.xp}',position=(-0.85,0.35),scale=2,color=color.yellow)
gold_text=Text(text=f'Gold: {game_state.gold}',position=(-0.85,0.30),scale=2,color=color.gold)
floor_text=Text(text=f'Floor: {game_state.floor}',position=(0.65,0.45),scale=2)

def update_ui():
    hp_text.text,xp_text.text,gold_text.text=f'HP: {max(0,game_state.hp)}/{game_state.max_hp}',f'XP: {game_state.xp}',f'Gold: {game_state.gold}'
    if game_state.xp>=game_state.level*100:
        game_state.level+=1; game_state.max_hp+=20; game_state.hp=game_state.max_hp; game_state.damage+=5
        level_text.text=f'Level {game_state.level} ({selected_class.title()})'
    if game_state.hp<=0:
        Text(text=f'GAME OVER\\nFloor: {game_state.floor} | Level: {game_state.level} | Kills: {game_state.kills}',origin=(0,0),scale=3,color=color.red)
        application.pause()

def update():
    game_state.attack_timer-=time.dt
    if mouse.left and game_state.attack_timer<=0:
        game_state.attack_timer=0.4
        for monster in monsters[:]:
            if distance(monster.position,player.position)<3:
                forward=Vec3(0,0,1).rotated((0,player.rotation_y,0))
                if forward.dot((monster.position-player.position).normalized())>0.25:
                    monster.hp-=game_state.damage
                    if monster.hp<=0:
                        game_state.kills+=1; game_state.xp+=monster.xp_reward; game_state.gold+=monster.gold_reward
                        update_ui()
                        monsters.remove(monster)
                        destroy(monster)

DirectionalLight(y=2,z=3); AmbientLight(color=color.rgb(25,25,30)); Sky(color=color.rgb(8,8,12))
Text(text=f'{selected_class.title()} | WASD: Move | Mouse: Look | LMB: Attack',position=(0,-0.45),origin=(0,0),scale=1.4)
app.run()
