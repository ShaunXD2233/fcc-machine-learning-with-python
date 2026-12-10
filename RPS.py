def _beats(move):
    return {"R": "P", "P": "S", "S": "R"}[move]


def _loses_to(move):
    return {"R": "S", "P": "R", "S": "P"}[move]


def _outcome(my_move, opp_move):
    if _beats(opp_move) == my_move:
        return 1
    if _beats(my_move) == opp_move:
        return -1
    return 0


def player(
    prev_play,
    opponent_history=[],
    my_history=[],
    strat_scores={},
    last_preds={},
    recent_results=[],
):
    if prev_play == "":
        opponent_history.clear()
        my_history.clear()
        strat_scores.clear()
        last_preds.clear()
        recent_results.clear()
        guess = "P"
        my_history.append(guess)
        return guess

    opponent_history.append(prev_play)
    n = len(opponent_history)

    if my_history:
        last_my = my_history[-1]
        res = _outcome(last_my, prev_play)
        recent_results.append(res)
        if len(recent_results) > 40:
            recent_results.pop(0)

        # 对历史预测打分（近期权重更高）
        for name, pred in last_preds.items():
            if pred is not None:
                delta = 1.0 if _beats(prev_play) == pred else (-1.0 if _beats(pred) == prev_play else -0.15)
                strat_scores[name] = strat_scores.get(name, 0.0) * 0.96 + delta

    preds = {}

    # 1. 对手自身序列 n-gram 预测
    opp_next = None
    for k in (4, 3, 2):
        if n > k:
            pat = "".join(opponent_history[-k:])
            follow = [
                opponent_history[i + k]
                for i in range(n - k)
                if "".join(opponent_history[i : i + k]) == pat
            ]
            if follow:
                opp_next = max(set(follow), key=follow.count)
                break
    if opp_next is None:
        freq = {m: opponent_history.count(m) for m in ("R", "P", "S")}
        opp_next = max(freq, key=freq.get)
    preds["ngram"] = _beats(opp_next)

    # 2. Abbey 专项反制：记录我上一手为 last_my 时，对手下一步最常出什么
    if len(my_history) >= 2:
        last_my = my_history[-1]
        # my_history[i-1] 是第 i 轮我出的招，opponent_history[i] 是第 i+1 轮对手出的招
        next_opp_given_my = [
            opponent_history[i]
            for i in range(1, len(my_history))
            if my_history[i - 1] == last_my and i < len(opponent_history)
        ]
        if next_opp_given_my:
            likely_opp = max(set(next_opp_given_my), key=next_opp_given_my.count)
            preds["abbey_pair"] = _beats(likely_opp)

    # 3. 双层预测反制（对手预测我下一步会出 _beats(prev_play)）
    assumed_my_next = _beats(prev_play)
    bot_expected_opp = _beats(assumed_my_next)
    preds["counter_bot"] = _beats(bot_expected_opp)

    # 4. 破局招：当最近 30 局胜率偏低或平局过多时，换一个非平局倾向的招打破死循环
    if len(recent_results) >= 15:
        wins = recent_results.count(1)
        losses = recent_results.count(-1)
        if wins <= losses + 1 and my_history:
            preds["breaker"] = _loses_to(my_history[-1])

    best_name = max(preds.keys(), key=lambda k: strat_scores.get(k, 0.0))
    guess = preds[best_name]

    last_preds.clear()
    last_preds.update(preds)
    my_history.append(guess)
    return guess
