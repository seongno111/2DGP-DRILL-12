from pico2d import *

import random
import math

import common
import game_framework
import game_world
from behavior_tree import BehaviorTree, Action, Sequence, Condition, Selector


# zombie Run Speed
PIXEL_PER_METER = (10.0 / 0.3)  # 10 pixel 30 cm
RUN_SPEED_KMPH = 10.0  # Km / Hour
RUN_SPEED_MPM = (RUN_SPEED_KMPH * 1000.0 / 60.0)
RUN_SPEED_MPS = (RUN_SPEED_MPM / 60.0)
RUN_SPEED_PPS = (RUN_SPEED_MPS * PIXEL_PER_METER)

# zombie Action Speed
TIME_PER_ACTION = 0.5
ACTION_PER_TIME = 1.0 / TIME_PER_ACTION
FRAMES_PER_ACTION = 10.0

animation_names = ['Walk', 'Idle']


class Zombie:
    images = None

    def load_images(self):
        if Zombie.images == None:
            Zombie.images = {}
            for name in animation_names:
                Zombie.images[name] = [load_image("./zombie/" + name + " (%d)" % i + ".png") for i in range(1, 11)]
            Zombie.font = load_font('ENCR10B.TTF', 40)
            Zombie.marker_image = load_image('hand_arrow.png')


    def __init__(self, x=None, y=None):
        self.x = x if x else random.randint(100, 1180)
        self.y = y if y else random.randint(100, 924)
        self.load_images()
        self.dir = 0.0      # radian 값으로 방향을 표시
        self.speed = 0.0
        self.frame = random.randint(0, 9)
        self.state = 'Idle'
        self.ball_count = 0


        self.tx, self.ty = 1000, 1000
        # 여기를 채우시오.

        self.build_behavior_tree()

        self.patrol_locations = [(43,274), (1118, 274), (1050, 494), (575, 804), (235, 991), (575, 804), (1050, 494), (1118, 274)]
        self.loc_no = 0


    def get_bb(self):
        return self.x - 50, self.y - 50, self.x + 50, self.y + 50


    def update(self):
        self.frame = (self.frame + FRAMES_PER_ACTION * ACTION_PER_TIME * game_framework.frame_time) % FRAMES_PER_ACTION
        # fill here
        self.bt.run()# 매 프레임 마다 행동트리를 root부터 실행


    def draw(self):
        if math.cos(self.dir) < 0:
            Zombie.images[self.state][int(self.frame)].composite_draw(0, 'h', self.x, self.y, 100, 100)
        else:
            Zombie.images[self.state][int(self.frame)].draw(self.x, self.y, 100, 100)
        self.font.draw(self.x - 10, self.y + 60, f'{self.ball_count}', (0, 0, 255))
        Zombie.marker_image.draw(self.tx+25, self.ty-25)
        draw_circle(self.x, self.y, int(7.0 * PIXEL_PER_METER), 255, 255, 255)



        draw_rectangle(*self.get_bb())

    def handle_event(self, event):
        pass

    def handle_collision(self, group, other):
        if group == 'zombie:ball':
            self.ball_count += 1


    def set_target_location(self, x=None, y=None):
        if x is None or y is None:
           raise ValueError('목적위치가 설정되어야 합니다.')
        self.tx, self.ty = x, y
        return BehaviorTree.SUCCESS



    #거리 비교 함수
    def distance_less_than(self, x1, y1, x2, y2, r): # r은 meter단위
        distance2 = (x1 - x2) ** 2 + (y1 - y2) ** 2
        return distance2 < (r*PIXEL_PER_METER) ** 2
        # 여기를 채우시오.
        pass



    def move_little_to(self, tx, ty):
        # frame_time을 이용해서 이동거리 계산
        distance = RUN_SPEED_PPS * game_framework.frame_time
        self.dir = math.atan2(ty - self.y, tx - self.x)  # 각도 구하기
        self.x += distance * math.cos(self.dir)
        self.y += distance * math.sin(self.dir)


    def run_little_to(self, tx, ty):
        # frame_time을 이용해서 이동거리 계산
        distance = RUN_SPEED_PPS * game_framework.frame_time
        self.dir = math.atan2(ty - self.y, tx - self.x)  # 각도 구하기
        self.x -= distance * math.cos(self.dir)
        self.y -= distance * math.sin(self.dir)


    def move_to(self, r=0.5):
        self.state = 'Walk'
        self.move_little_to(self.tx, self.ty) #목표로 조금 이동
        if self.distance_less_than(self.tx, self.ty, self.x, self.y, r):
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.RUNNING



    def set_random_location(self):
        self.tx, self.ty = random.randint(100, 1180), random.randint(100, 924)
        return BehaviorTree.SUCCESS


    def if_boy_nearby(self, distance):
        if self.distance_less_than(common.boy.x, common.boy.y, self.x, self.y, distance):
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.FAIL


    def run(self):
        self.state = 'Walk'
        self.run_little_to(common.boy.x, common.boy.y)
        return BehaviorTree.RUNNING

    def move_to_boy(self, r=0.5):
        self.state = 'Walk'
        self.move_little_to(common.boy.x, common.boy.y)
        if self.distance_less_than(common.boy.x, common.boy.y, self.x, self.y, r):
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.RUNNING

    def get_patrol_location(self):
        self.tx, self.ty = self.patrol_locations[self.loc_no]
        self.loc_no = (self.loc_no + 1) % len(self.patrol_locations)
        return BehaviorTree.SUCCESS

    def check_ball(self):
        if self.ball_count > common.boy.ball_count:
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.FAIL

    def build_behavior_tree(self):
        # 기본 동작 노드
        a1 = Action('Set Target Location', self.set_target_location, 500, 500)
        a2 = Action('Move To Target', self.move_to, 0.5)
        a3 = Action('Set Random Location', self.set_random_location)
        wander = Sequence('Wander', a3, a2)

        # 근처 확인 및 공 비교 조건/행동
        c1 = Condition('소년이 근처에 있는가', self.if_boy_nearby, 7)
        c2 = Condition('좀비가 소년보다 공을 더 많이 가지고 있는가', self.check_ball)
        a4 = Action('소년을 추적', self.move_to_boy)
        a6 = Action('도주', self.run)

        # 소년이 근처일 때: (좀비가 공이 더 많으면 추적) 아니면 도주
        chase_when_more_balls = Sequence('ChaseWhenMoreBalls', c2, a4)
        chase_or_run_when_near = Sequence('WhenNear', c1, Selector('ChaseOrRun', chase_when_more_balls, a6))

        # 최상위 루트: 근처 행동 우선, 아니면 wander
        root = Selector('Root', chase_or_run_when_near, wander)

        self.bt = BehaviorTree(root)

        self.bt = BehaviorTree(root)
