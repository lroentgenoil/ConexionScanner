from views.app_view import AppView
from controllers.server_controller import ServerController

# Callback para cambiar indicador en la vista
def set_indicator(color):
    try:
        view.set_indicator(color)
    except Exception:
        pass

server = ServerController(set_indicator_callback=set_indicator)

view = AppView(
    start_server_callback=server.start_server,
    test_scan_callback=server.test_scan,
    exit_callback=server.stop_app
)

if __name__ == "__main__":
    view.run()