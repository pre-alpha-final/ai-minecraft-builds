# INTERNAL CALLBACK - do not run manually. Count plot readiness.
execute if score mk28_phase mk28_install matches 2 if score mk28_ready mk28_install matches 0..7 run scoreboard players add mk28_ready mk28_install 1
execute if score mk28_phase mk28_install matches 2 if score mk28_ready mk28_install matches 8 run schedule delay add _mountain_king_remove_tickingarea 2 replace
