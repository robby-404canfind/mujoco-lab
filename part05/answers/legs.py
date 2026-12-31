def groups(model):
    result = {}
    for i in range(model.nu):
        joint = model.joint(int(model.actuator_trnid[i, 0])).name
        leg = joint.split("_")[0]
        result.setdefault(leg, []).append((i, joint))
    return result
