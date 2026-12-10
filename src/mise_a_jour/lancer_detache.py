import mise_a_jour


def lancer_detache(cmd):
    """Lance cmd dans un processus sans fenêtre qui survit à la fermeture de Fily.
    Pas de DETACHED_PROCESS : sans console, PowerShell se ferme aussitôt sans rien faire (bug connu dans LMAgent)."""
    sans_fenetre = getattr(mise_a_jour.subprocess, "CREATE_NO_WINDOW", 0) | getattr(mise_a_jour.subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    hors_job = getattr(mise_a_jour.subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0)
    try:
        mise_a_jour.subprocess.Popen(cmd, creationflags=sans_fenetre | hors_job, close_fds=True)
    except OSError:   # le processus n'a pas le droit de sortir de son groupe (job) : sans cette option
        mise_a_jour.subprocess.Popen(cmd, creationflags=sans_fenetre, close_fds=True)
