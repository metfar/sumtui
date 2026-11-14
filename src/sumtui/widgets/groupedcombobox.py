#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#pylint:disable=W0301
#
#  Copyright 2018- William Martinez Bas <metfar@gmail.com>
#  GPL-2.0-or-later
"""SUM TUI selectable grouped choices, keeping section headings nonselectable.""";
from sumtui.widgets.forms import Choice;
from sumui.selection_models import ComboEntry, ComboModel;


class GroupedComboBox(Choice):
    def __init__(self, entries=(), value=None, on_change=None, width=None, theme=None):
        self.model = ComboModel(entries, value=value, mode="selection");
        super().__init__(self._choice_rows(), value=self.model.value,
                         on_change=self._changed, width=width, theme=theme);
        self.external_change = on_change;

    def _choice_rows(self):
        return [(item.label, item.value if item.selectable else None) for item in self.model.entries];

    def _changed(self, value):
        self.model.choose(value);
        if self.external_change is not None:
            self.external_change(value);

    def set_entries(self, entries):
        previous = self.value;
        self.model.set_entries(entries);
        self.options = self._choice_rows();
        self.set_value(previous, notify=False);
        return self;

    def select(self, index, notify=True):
        if not self.options:
            return False;
        direction = 1 if int(index) >= self.index else -1;
        target = int(index);
        for unused in range(len(self.options)):
            target = max(0, min(len(self.options) - 1, target));
            if self.options[target][1] is not None:
                return super().select(target, notify=notify);
            target += direction;
        return False;
