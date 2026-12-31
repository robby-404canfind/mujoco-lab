def photograph(renderer, data):
    renderer.update_scene(data, camera="inspection")
    return renderer.render().copy()
