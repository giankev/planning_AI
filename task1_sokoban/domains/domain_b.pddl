(define (domain sokoban-b)
 (:requirements :strips :typing)
 (:types cell box direction)
 (:predicates
  (facing ?d - direction) (clockwise ?d ?e - direction)
  (edge ?x ?y - cell ?d - direction)
  (ordinary ?x - cell) (sink ?x - cell)
  (robot ?x - cell) (clear ?x - cell)
  (at ?b - box ?x - cell) (occupied ?x - cell) (delivered ?b - box))

 (:action walk
  :parameters (?x ?y - cell ?d - direction)
  :precondition (and (facing ?d) (robot ?x) (edge ?x ?y ?d) (clear ?y))
  :effect (and (not (robot ?x)) (robot ?y) (clear ?x) (not (clear ?y))))

 (:action push
  :parameters (?x ?y ?z - cell ?d - direction ?b - box)
  :precondition (and (facing ?d) (robot ?x) (edge ?x ?y ?d) (edge ?y ?z ?d)
                     (at ?b ?y) (clear ?z) (ordinary ?z))
  :effect (and (not (robot ?x)) (robot ?y) (clear ?x)
               (not (at ?b ?y)) (not (occupied ?y))
               (at ?b ?z) (occupied ?z) (not (clear ?z))))

 (:action deliver
  :parameters (?x ?y ?z - cell ?d - direction ?b - box)
  :precondition (and (facing ?d) (robot ?x) (edge ?x ?y ?d) (edge ?y ?z ?d)
                     (at ?b ?y) (clear ?z) (sink ?z))
  :effect (and (not (robot ?x)) (robot ?y) (clear ?x)
               (not (at ?b ?y)) (not (occupied ?y)) (delivered ?b)))
 (:action right
  :parameters (?d ?e - direction)
  :precondition (and (facing ?d) (clockwise ?d ?e))
  :effect (and (not (facing ?d)) (facing ?e)))
 (:action left
  :parameters (?d ?e - direction)
  :precondition (and (facing ?d) (clockwise ?e ?d))
  :effect (and (not (facing ?d)) (facing ?e)))
)
