"""Conservative inventory of known text labels in the ordinary-user landing HTML."""
from html.parser import HTMLParser


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "template", "head"):
            self.skip.append(tag)

    def handle_endtag(self, tag):
        if self.skip and self.skip[-1] == tag:
            self.skip.pop()

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data.strip())


def landing_hints(html):
    parser = _Text()
    parser.feed(html)
    text = " ".join(parser.parts)
    groups = {
        "device_status": ("设备信息", "设备状态", "网关信息", "状态"),
        "wan_status": ("WAN连接", "网络连接", "网络状态", "宽带连接"),
        "usb_storage": ("存储管理", "存储状态", "存储设置"),
        "backup_text": ("配置备份", "备份配置", "配置导出", "导出配置"),
    }
    return {name: any(label in text for label in labels)
            for name, labels in groups.items()}


def print_hints(html):
    print("Static landing-page text hints (not permission checks):")
    for name, found in landing_hints(html).items():
        print(f"  {name}: {'present' if found else 'not observed'}")
    print("No backup endpoint was invoked; a missing label does not prove absence.")
