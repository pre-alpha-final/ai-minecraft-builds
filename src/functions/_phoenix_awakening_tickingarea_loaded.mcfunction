# INTERNAL CALLBACK - do not run manually. Count plot readiness.
execute if score ph25_phase ph25_install matches 2 if score ph25_ready ph25_install matches 0..1 run scoreboard players add ph25_ready ph25_install 1
execute if score ph25_phase ph25_install matches 2 if score ph25_ready ph25_install matches 2 run schedule delay add _phoenix_awakening_remove_tickingarea 2 replace
