import threading
from collections import OrderedDict
from concurrent.futures import Future
from functools import wraps


def shared_cache(maxsize: int):
    """Like lru_cache, but calls with the same arguments at the same moment are worked out only once.

    The preview, the search and the page that opens often ask for the same query together.
    """

    def decorate(function):
        results: OrderedDict[tuple, Future] = OrderedDict()
        lock = threading.Lock()

        @wraps(function)
        def call(*key):
            with lock:
                result = results.get(key)
                mine = result is None
                if mine:
                    result = results[key] = Future()
                    if len(results) > maxsize:
                        results.popitem(last=False)
                else:
                    results.move_to_end(key)
            if mine:
                try:
                    result.set_result(function(*key))
                except BaseException as error:
                    with lock:
                        if results.get(key) is result:
                            del results[key]
                    result.set_exception(error)
            return result.result()

        return call

    return decorate
