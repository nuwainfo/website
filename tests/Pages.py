#!/usr/bin/env python
# -*- coding: utf-8 -*-
# $Id$
#
# Copyright (c) 2026 Nuwa Information Co., Ltd, All Rights Reserved.
#
# Licensed under the Proprietary License,
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at our web site.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# $Author$
# $Date$
# $Revision$

"""Reader actions for the original Nuwa blog layout."""

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC


class BlogPage:
    TITLE = (By.CSS_SELECTOR, 'article.entry h2.post-title')
    BODY = (By.CSS_SELECTOR, 'article.entry .post-details-content')

    def __init__(self, browser, wait, baseURL, locale='zh-hant'):
        self.browser = browser
        self.wait = wait
        self.baseURL = baseURL
        self.locale = locale

    def openList(self):
        self.browser.get(self.baseURL + f'/{self.locale}/blog/')
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'article.entry')))

    def openPost(self, title):
        link = self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, title)))
        link.click()
        self.wait.until(EC.visibility_of_element_located(self.TITLE))

    @property
    def feedURL(self):
        link = self.wait.until(EC.presence_of_element_located(
            (By.CSS_SELECTOR, 'head link[type="application/rss+xml"]')))
        return link.get_attribute('href')

    @property
    def articleText(self):
        return self.wait.until(EC.visibility_of_element_located(self.BODY)).text

    def postPosition(self, title):
        links = self.browser.find_elements(By.CSS_SELECTOR, 'article.entry .post-title a')
        return [link.text for link in links].index(title)

    def containsPost(self, title):
        return bool(self.browser.find_elements(By.LINK_TEXT, title))
