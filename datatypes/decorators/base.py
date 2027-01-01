import functools
import inspect
import re
from collections.abc import Callable
from typing import Any, Self

from ..compat import *
from .. import logging


#logger = logging.getLogger(__name__)


class Decorator(object):
    """A decorator class that can be extended to allow you to handle
    decorators with no arguments, and decorators with arguments using the
    same code paths

    May be invoked as a simple, argument-less decorator (eg, `@decorator`) or
    with arguments customizing its behavior (eg,`@decorator(*args, **kwargs)`).

    To create your own decorators, just extend this class and override the
    decorate_func() method to decorate functions/methods and/or the
    decorate_class() method to decorate classes.

    based off of the task decorator in Fabric
    * https://github.com/fabric/fabric/blob/master/fabric/decorators.py#L15

    with modifications inspired by --
    * https://wiki.python.org/moin/PythonDecoratorLibrary#Class_method_decorator_using_instance
    * https://wiki.python.org/moin/PythonDecoratorLibrary#Creating_decorator_with_optional_arguments

    other links --
    * http://pythonconquerstheuniverse.wordpress.com/2012/04/29/python-decorators/
    * http://stackoverflow.com/questions/739654/
    * http://stackoverflow.com/questions/666216/decorator-classes-in-python
    """
    def __new__(cls, *args, **kwargs):
        instance = super().__new__(cls)

        instance.owner = None
        instance.target = None
        instance.name = None
        instance.decorator_args = ()
        instance.decorator_kwargs = {}

        if instance._is_possible_wrap_call(*args, **kwargs):
            if instance._is_class(args[0]):
                instance.target = args[0]
                instance.owner = args[0]
                instance._update_class_wrapper(instance, args[0])

                # here we do some magic stuff to return the class back in
                # case this is a class decorator, we do this so we don't
                # wrap the class, thus causing things like isinstance()
                # checks to fail or the class variables being hidden
                instance = instance.decorate_class(args[0])

            elif instance._is_function(args[0]):
                instance.target = instance.decorate_func(args[0])
                instance._update_func_wrapper(instance, args[0])

            else:
                instance.decorator_args = args
                instance.decorator_kwargs = kwargs

        else:
            instance.decorator_args = args
            instance.decorator_kwargs = kwargs

        return instance

    def _is_class(self, target: type|Any) -> bool:
        return isinstance(target, type)
#         return inspect.isclass(target)

    def _is_function(self, target: Callable|Any) -> bool:
        return (
            inspect.isroutine(target)
#             or inspect.isfunction(target)
#             or inspect.ismethod(target)
            or isinstance(target, (classmethod, staticmethod))
        )

    def _is_wrappable(self, target: type|Callable|Any) -> bool:
        return self._is_function(target) or self._is_class(target)

    def _is_possible_wrap_call(self, *args, **kwargs) -> bool:
        return len(args) == 1 and not kwargs

    def _update_func_wrapper(self, wrapper: Self|Callable, wrapped: Callable):
        wrapper.__orig_module__ = wrapper.__module__
        wrapper.__orig_name__ = getattr(wrapper, "__name__", "<UNKNOWN>")
        wrapper.__orig_qualname__ = getattr(
            wrapper,
            "__qualname__",
            "<UNKNOWN>"
        )
        wrapper.__orig_doc__ = wrapper.__doc__
        wrapper.__orig_decorator__ = self

        # https://docs.python.org/3/library/functools.html#functools.update_wrapper
        functools.update_wrapper(wrapper, wrapped, updated=())

    def _update_class_wrapper(self, wrapper: Self|type, wrapped: type):
        wrapper.__orig_module__ = wrapper.__module__
        wrapper.__orig_doc__ = wrapper.__doc__
        wrapper.__orig_decorator__ = self

        if isinstance(wrapper, type):
            wrapper.__orig_name__ = wrapper.__name__
            wrapper.__orig_qualname__ = wrapper.__qualname__

        else:
            wrapper.__orig_name__ = wrapper.__class__.__name__
            wrapper.__orig_qualname__ = wrapper.__class__.__qualname__

        functools.update_wrapper(wrapper, wrapped, updated=())

    def __set_name__(self, owner: type, name: str):
        self.owner = owner
        self.name = name

    def __call__(self, *args, **kwargs):
        if self.target is None:
            # The decorator is being applied to something.
            if not self._is_possible_wrap_call(*args, **kwargs):
                raise TypeError("Expected exactly one decorated object")

            if self._is_class(args[0]):
                self.target = self.decorate_class(
                    args[0],
                    *self.decorator_args,
                    **self.decorator_kwargs,
                )

                self._update_class_wrapper(self, args[0])

                return self.target

            elif self._is_function(args[0]):
                self.target = self.decorate_func(
                    args[0],
                    *self.decorator_args,
                    **self.decorator_kwargs,
                )

                self._update_func_wrapper(self, args[0])

                return self

            else:
                raise TypeError(f"Unsupported decorated object: {target!r}")

        # The decorator has already been applied.
        return self.target(*args, **kwargs)
#         return self.invoke(self.target, *args, **kwargs)

    def __get__(self, instance: object, owner: type|None = None):
        if self.target is None:
            return self

        inner_wrapper = self.target.__get__(instance, owner)

        if inspect.iscoroutinefunction(inner_wrapper):
            async def outer_wrapper(*args, **kwargs):
                return await inner_wrapper(*args, **kwargs)

        else:
            def outer_wrapper(*args, **kwargs):
                return inner_wrapper(*args, **kwargs)

        self._update_func_wrapper(outer_wrapper, inner_wrapper)
        return outer_wrapper

#         @functools.wraps(bound)
#         def wrapper(*args, **kwargs):
#             return self.invoke(bound, *args, **kwargs)
# 
#         return wrapper

    def decorate_func(self, func, *decorator_args, **decorator_kwargs):
        """override this in a child class with your own logic, it must return a
        function that calls self.func

        :param func: callable, the function being decorated
        :param decorator_args: tuple, the arguments passed into the decorator
            (eg, @dec(1, 2))
        :param decorator_kwargs: dict, the named args passed into the decorator
            (eg, @dec(foo=1))
        :returns: the wrapped func with our decorator func
        """
        return func
#         raise NotImplementedError(
#             "decorator {} does not support function decoration".format(
#                 self.__class__.__name__
#             )
#         )

    def decorate_class(self, klass, *decorator_args, **decorator_kwargs):
        """override this in a child class with your own logic, it must return a
        function that returns klass or the like

        :param wrapped_class: type, the class object that is being decorated
        :param decorator_args: tuple, the arguments passed into the decorator
            (eg, @dec(1, 2))
        :param decorator_kwargs: dict, the named args passed into the decorator
            (eg, @dec(foo=1))
        :returns: the wrapped class
        """
        return klass
#         raise NotImplementedError(
#             "decorator {} does not support class decoration".format(
#                 self.__class__.__name__
#             )
#         )

