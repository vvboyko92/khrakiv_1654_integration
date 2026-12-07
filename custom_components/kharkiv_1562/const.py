"""Constants for Kharkiv 1562 integration."""
from datetime import timedelta

DOMAIN = "kharkiv_1562"
PLATFORMS = ["sensor", "binary_sensor"]
UPDATE_INTERVAL = timedelta(minutes=5)
SITE = "https://1562.kharkivrada.gov.ua"
PAGE_URL = SITE + "/perelik-vsi/"
API_URL = SITE + "/ajax/inform/informList-v2.php"
CONF_STREET_ID = "street_id"
CONF_HOUSE_ID = "house_id"
CONF_STREET = "street"
CONF_HOUSE = "house"

# Filter values observed in the provided browser request (7 December 2026).
# These correspond to the website's broad filter selections.
ORGANIZATIONS = [184, 155, 171, 167]
SERVICE_GROUPS = [12, 7, 3, 4, 22, 11, 2, 8]
INFORM_TYPES = [
    878, 801, 849, 797, 867, 803, 897, 889, 855, 852, 881, 880,
    879, 799, 850, 795, 802, 805, 882, 861, 807, 868, 884, 898,
    888, 866, 863, 864, 804, 883, 862, 806, 865, 885, 844, 834,
    815, 902, 890, 845, 816, 814, 825, 826, 887, 873, 874, 800,
    796, 859, 896, 860, 857, 856, 876, 870, 875, 798, 794, 858,
    909, 907, 918, 915, 919, 908, 906, 913, 911, 912, 811, 833,
    903, 810, 808, 812, 809,
]
DISTRIBUTION_POINTS = [2, 4, 1, 7, 8, 5, 9, 6, 3]
