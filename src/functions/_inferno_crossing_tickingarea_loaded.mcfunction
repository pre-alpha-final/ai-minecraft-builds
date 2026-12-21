# INTERNAL CALLBACK - do not run manually. Count plot readiness.
execute if score ic27_phase ic27_install matches 2 if score ic27_ready ic27_install matches 0..1 run scoreboard players add ic27_ready ic27_install 1
execute if score ic27_phase ic27_install matches 2 if score ic27_ready ic27_install matches 2 run schedule delay add _inferno_crossing_remove_tickingarea 2 replace
