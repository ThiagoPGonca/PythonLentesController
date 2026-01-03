from infra.excel_repo import ExcelRepo
from core.service import EstoqueService
from src.ui.tk_app import EstoqueApp


def main():
    repo = ExcelRepo("estoque.xlsx")
    repo.ensure_file()

    service = EstoqueService(repo)

    app=EstoqueApp(service)
    app.mainloop()

    #run_cli(service)


if __name__ == "__main__":
    main()
