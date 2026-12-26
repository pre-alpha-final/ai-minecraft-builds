# INTERNAL CALLBACK - do not run manually. Count plot readiness.
execute if score mk30_phase mk30_install matches 2 if score mk30_ready mk30_install matches 0..7 run scoreboard players add mk30_ready mk30_install 1
execute if score mk30_phase mk30_install matches 2 if score mk30_ready mk30_install matches 8 run schedule delay add _mountain_king_scripted_remove_tickingarea 2 replace
