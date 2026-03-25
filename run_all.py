from meesho import main as meesho_main
from flipkart import main as flipkart_main


def main():
    print("Running meesho workflow first...")
    meesho_main()
    print("Finished meesho workflow. Running flipkart workflow...")
    flipkart_main()
    print("Finished flipkart workflow.")


if __name__ == "__main__":
    main()
