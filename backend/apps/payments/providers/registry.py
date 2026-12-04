from .credit import Digipay, SnappPay, Tara, TorobPay
from .zibal import Zibal


ADAPTERS = {
    "zibal": Zibal(),
    "torob-pay": TorobPay(),
    "digipay": Digipay(),
    "tara": Tara(),
    "snapp-pay": SnappPay(),
}
