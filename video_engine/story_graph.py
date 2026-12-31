"""Branching storyboard graphs with explicit choices, continuity and emotions."""
from dataclasses import dataclass
from math import isfinite
from .story_continuity import Scene,compile_story,CompiledStory

@dataclass(frozen=True)
class StoryNode:
    key: str
    scene: Scene
    choices: tuple[tuple[str,str],...]=()
    emotions: tuple[tuple[str,float],...]=()

@dataclass(frozen=True)
class StoryRoute:
    keys: tuple[str,...]
    compiled: CompiledStory
    emotions: tuple[tuple[tuple[str,float],...],...]

class StoryGraph:
    def __init__(self,nodes,start):
        nodes=tuple(nodes)
        self.nodes={}
        for node in nodes:
            if not isinstance(node,StoryNode) or not node.key.strip() or node.key in self.nodes:
                raise ValueError("Invalid or duplicate node")
            labels=[x[0] for x in node.choices]
            if len(set(labels))!=len(labels) or any(not x.strip() for x in labels):
                raise ValueError("Invalid choice labels")
            people=set()
            for name,emotion in node.emotions:
                if name not in node.scene.cast or name in people or not isfinite(emotion) or not -1<=emotion<=1:
                    raise ValueError("Invalid emotion annotation")
                people.add(name)
            self.nodes[node.key]=node
        if start not in self.nodes:raise ValueError("Unknown start")
        for node in nodes:
            if any(target not in self.nodes for _,target in node.choices):raise ValueError("Unknown choice target")
        self.start=start
        seen=set();visiting=set()
        def visit(key):
            if key in visiting:raise ValueError("Story graph cycle")
            if key in seen:return
            visiting.add(key)
            for _,target in self.nodes[key].choices:visit(target)
            visiting.remove(key);seen.add(key)
        visit(start)
        if len(seen)!=len(self.nodes):raise ValueError("Unreachable story node")

    def resolve(self,characters,choices=(),initial_facts=()):
        """Follow explicit user choice labels; compile selected route for continuity."""
        choices=iter(choices);keys=[];scenes=[];emotions=[]
        key=self.start
        while True:
            node=self.nodes[key];keys.append(key);scenes.append(node.scene);emotions.append(node.emotions)
            options=dict(node.choices)
            if not options:
                if next(choices,None) is not None:raise ValueError("Unused story choices")
                break
            if len(options)==1:key=next(iter(options.values()));continue
            label=next(choices,None)
            if label not in options:raise ValueError(f"Choice required at {key}")
            key=options[label]
        return StoryRoute(tuple(keys),compile_story(characters,scenes,initial_facts),tuple(emotions))

    def validate_all_routes(self,characters,initial_facts=(),max_routes=128):
        """Compile every terminal path up to a caller-set bound; no silent pruning."""
        if type(max_routes) is not int or max_routes<1:raise ValueError("Invalid route bound")
        characters=tuple(characters);initial_facts=tuple(initial_facts)
        stack=[(self.start,())];routes=[]
        while stack:
            key,labels=stack.pop()
            choices=self.nodes[key].choices
            if not choices:
                if len(routes)>=max_routes:raise ValueError("Story route limit exceeded")
                routes.append(self.resolve(characters,labels,initial_facts))
            elif len(choices)==1:
                stack.append((choices[0][1],labels))
            else:
                for label,target in reversed(choices):stack.append((target,labels+(label,)))
        return tuple(routes)
