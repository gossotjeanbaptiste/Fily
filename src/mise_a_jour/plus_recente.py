import mise_a_jour


def plus_recente(distante, locale=mise_a_jour.__version__):
    return mise_a_jour.numero(distante) > mise_a_jour.numero(locale)
